"""Check that the workshop study can reuse the same PDFs in each exercise."""

import os
import subprocess
import sys
from pathlib import Path


def test_workshop_probe_exports_the_three_print_packs(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[1]
    output = tmp_path / "workshop"
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", "docs/issue-3-workshop-pack-set-probe.py", str(output)],
        cwd=repo,
        env=os.environ | {"PYTHONPATH": str(repo)},
        capture_output=True,
        encoding="utf-8",
        timeout=45,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    packs = sorted(output.glob("*.pdf"))
    assert [pack.name for pack in packs] == [f"twinkle-level-{level}.pdf" for level in (1, 2, 3)]
    assert all(pack.read_bytes().startswith(b"%PDF-") for pack in packs)
