"""Generate isolated share-flow research pages and measure section-start timing."""

import argparse
import json
import os
import platform
import subprocess
from collections import defaultdict
from hashlib import sha256
from html import escape
from importlib.metadata import version
from pathlib import Path
from typing import Any

import mido
import numpy as np
from music21 import bar, converter, midi, stream

from app.core import practice_audio as audio
from app.core.musicxml import parse
from app.core.project_pack import render_project_pdf
from app.models.practice_audio import PracticeAudioArtifact
from app.models.project import Project
from app.models.score import Score

SONGS = ("twinkle", "row_row_row_your_boat", "happy_birthday")


def timeline(midi_file: mido.MidiFile) -> tuple[dict[int, float], set[int], int]:
    tick = 0
    seconds = 0.0
    tempo = 500_000
    times = {}
    notes = set()
    changes = set()
    for event in mido.merge_tracks(midi_file.tracks):
        tick += event.time
        seconds += mido.tick2second(event.time, midi_file.ticks_per_beat, tempo)
        times[tick] = seconds
        if event.type == "set_tempo":
            tempo = event.tempo
            changes.add((tick, tempo))
        elif event.type == "note_on" and event.velocity and event.channel != audio.CLICK_CHANNEL:
            notes.add(tick)
    return times, notes, len(changes)


def sound_check(practice: mido.MidiFile, mp3: Path, times: list[float]) -> list[dict[str, float]]:
    rate = audio.SAMPLE_RATE
    pcm = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(mp3), "-f", "s16le", "-ar", str(rate), "-ac", "1", "-",
    ])
    decoded = np.frombuffer(pcm, dtype="<i2").astype(float)
    reference = np.asarray(audio._mixdown(audio._extract_note_events(practice)), dtype=float)
    assert abs(len(decoded) - len(reference)) <= rate * 0.05
    stats = []
    margin = round(rate * 0.10)
    for seconds in times:
        start = round(seconds * rate) - margin
        ref = reference[start:start + 5 * margin]
        search = decoded[start - margin:start + 6 * margin]
        energy = np.convolve(search ** 2, np.ones(len(ref)), mode="valid")
        denominator = np.linalg.norm(ref) * np.sqrt(energy)
        corr_by_lag = np.correlate(search, ref, mode="valid") / np.maximum(denominator, 1)
        offset = int(np.argmax(corr_by_lag))
        lag = offset - margin
        corr = float(corr_by_lag[offset])
        assert abs(lag) <= rate * 0.02 and corr > 0.85, (mp3.name, seconds, lag, corr)
        stats.append({"mp3_lag_ms": round(1000 * lag / rate, 3), "pcm_corr": round(corr, 4)})
    return stats


def measure_offsets(score: Score, parsed: stream.Score) -> dict[int, float]:
    measures = list(parsed.parts[0].getElementsByClass(stream.Measure))
    if (
        len(parsed.parts) != 1 or list(parsed.recurse().getElementsByClass(bar.Repeat))
        or [m.number for m in measures] != list(range(1, score.measures + 1))
    ):
        return {}
    return {m.number: float(m.offset) for m in measures}


def starts(score: Score, offsets: dict[int, float], source: mido.MidiFile,
           practice: mido.MidiFile, bpm: int) -> list[dict[str, Any]]:
    _, source_notes, _ = timeline(source)
    times, practice_notes, tempo_count = timeline(practice)
    assert source.ticks_per_beat == practice.ticks_per_beat
    meter = audio._first_time_signature(source)
    ticks = source.ticks_per_beat
    shift = audio._count_in_ticks(ticks, meter)
    print(f"bpm={bpm} meter={meter[0]}/{meter[1]} count_in_ticks={shift} tempo_events={tempo_count}")
    result = []
    for section in score.sections:
        measure = section.start_measure
        ql = offsets.get(measure)
        if ql is None or round(ql * ticks) not in source_notes:
            continue
        practice_tick = round(ql * ticks) + shift
        if practice_tick not in practice_notes:
            continue
        naive = measure * meter[0] * 4 / meter[1] * 60 / bpm
        seconds = times[practice_tick]
        result.append({"section": section.section, "measures": [measure, section.end_measure],
                       "tick": practice_tick, "start_s": round(seconds, 6),
                       "naive_s": round(naive, 6), "drift_s": round(seconds - naive, 6)})
    return result


def write_page(path: Path, title: str, assets: list[PracticeAudioArtifact],
               buttons: list[dict[str, Any]] | None) -> None:
    pdf = f"{title}/pack.pdf"
    links = "".join(f'<li>{escape(v.label)} <a href="{escape(Path(v.mp3_path).as_posix())}">MP3</a> '
                    f'<a href="{escape(Path(v.midi_path).as_posix())}">MIDI</a></li>' for v in assets)
    controls = ""
    if buttons is not None:
        slow = next(v for v in assets if v.variant == "70percent")
        actions = "".join(f'<li><button value="{s["start_s"]}">{s["section"]} '
                          f'{s["measures"][0]}–{s["measures"][1]} · 70% 播放</button></li>' for s in buttons)
        controls = f'<h2>段落練習</h2><ul>{actions}</ul>' if actions else '<p>段落定位不可用，請使用原音檔。</p>'
        if actions:
            controls += f'<audio controls preload="metadata" src="{escape(Path(slow.mp3_path).as_posix())}"></audio>'
            controls += '''<p id="status" role="status"></p><script>
const player = document.querySelector('audio');
document.querySelectorAll('button').forEach(button => button.onclick = async () => {
  try {
    player.currentTime = Number(button.value);
    await player.play();
    document.getElementById('status').textContent = button.textContent;
  } catch {
    document.getElementById('status').textContent = '無法從段落播放，請開啟原音檔。';
  }
});
</script>'''
    page = f'''<!doctype html>
<html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · 段落研究</title>
<style>iframe,audio{{width:100%}} iframe{{height:45vh}} li{{margin-block:.5rem}} button{{min-height:44px}}</style>
<main><h1>{title} · 段落研究</h1><p>任務：在譜上找最後一次出現的副歌小節，以 70% 練三次，再回到同一段。</p>
<a href="{pdf}">開啟 PDF</a><iframe title="練習譜 PDF" src="{pdf}"></iframe>
{controls}<h2>原始練習音檔</h2><ul>{links}</ul></main></html>
'''
    path.write_text(page, encoding="utf-8")


def fixture(root: Path, index: int, title: str) -> None:
    path = Path(f"samples/public_domain/{title}.musicxml")
    score, parsed = parse(path), converter.parse(path, forceSource=True)
    folder = root / title
    folder.mkdir()
    source_path = folder / "source.mid"
    with source_path.open("wb") as output:
        output.write(midi.translate.streamToMidiFile(parsed, addStartDelay=False).writestr())
    source = mido.MidiFile(source_path)
    project = Project(id=index, title=title, source_type="public_domain", license_confirmed=True,
                      score_json=score.model_dump_json(), midi_path=str(source_path.relative_to(root)))
    (folder / "pack.pdf").write_bytes(render_project_pdf(project))
    assets = audio.generate_practice_audio(project).variants
    print(f"{title} MusicXML_sha256={sha256(path.read_bytes()).hexdigest()} sections={len(score.sections)}")
    offsets = measure_offsets(score, parsed)
    by_variant = defaultdict(list)
    for item in assets:
        practice = mido.MidiFile(root / item.midi_path)
        rows = starts(score, offsets, source, practice, item.bpm)
        assert rows, title
        sound = sound_check(practice, root / item.mp3_path, [r["start_s"] for r in rows])
        by_variant[item.variant] = rows
        print(json.dumps({"variant": item.variant, "valid": len(rows), "total": len(score.sections),
                          "starts": [r | s for r, s in zip(rows, sound, strict=True)]}))
    slow = by_variant["70percent"]
    assert any(row["section"] == "chorus" for row in slow)
    assert not starts(score, {}, source, mido.MidiFile(root / assets[1].midi_path), assets[1].bpm)
    write_page(root / f"{title}-baseline.html", title, assets, None)
    write_page(root / f"{title}-candidate.html", title, assets, slow)
    write_page(root / f"{title}-fallback.html", title, assets, [])


def tempo_control() -> None:
    source = mido.MidiFile(ticks_per_beat=480)
    track = source.add_track()
    track.append(mido.MetaMessage("set_tempo", tempo=500_000, time=0))
    track.append(mido.MetaMessage("set_tempo", tempo=1_000_000, time=1920))
    track.append(mido.Message("note_on", note=60, time=1920))
    practice = audio._build_practice_midi(source, 120, 120, (4, 4))
    times, notes, _ = timeline(practice)
    assert notes == {5760} and times[5760] == 8.0
    print("synthetic_120_to_60 section_measure=3 actual=8.0 naive=6.0 drift=+2.0s")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for isolated, static research assets")
    root = parser.parse_args().output.resolve()
    root.mkdir(parents=True)
    os.environ["DATA_DIR"] = str(root)
    print(f"{platform.system()} Python {platform.python_version()} music21={version('music21')} mido={version('mido')}")
    print(subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0])
    tempo_control()
    for index, title in enumerate(SONGS, 1):
        fixture(root, index, title)
    print("PASS 3 fixture songs, 3 variants each, synthetic tempo and unknown-offset controls")


if __name__ == "__main__":
    main()
