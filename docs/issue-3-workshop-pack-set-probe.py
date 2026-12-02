"""Probe current per-project sharing against a paper pack-set assignment exercise."""

import argparse
import json
import os
import platform
from collections import Counter
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from httpx import Response


def expect(response: Response, status: int) -> None:
    assert response.status_code == status, (response.request.method, status, response.status_code)


def prepare(owner: TestClient, level: int, source: str = "public_domain") -> str:
    response = owner.post("/api/projects", json={"title": f"Twinkle L{level}", "source_type": source})
    expect(response, 201)
    project = f"/api/projects/{response.json()['id']}"
    fixture = Path("samples/public_domain/twinkle.musicxml")
    with fixture.open("rb") as song:
        expect(owner.post(f"{project}/import", files={"file": (fixture.name, song)}), 200)
    expect(owner.post(f"{project}/license", json={"confirmed": True}), 200)
    expect(owner.post(f"{project}/arrange", json={"level": level}), 200)
    return project


def issue_link(owner: TestClient, project: str) -> str:
    response = owner.post(f"{project}/share-link", json={"expires_in_days": 1})
    expect(response, 200)
    assert response.json()["status"] == "active"
    return response.json()["share_path"]


def assignments() -> None:
    for size in (10, 20, 30):
        paper = {f"S{i + 1:02}": i % 3 + 1 for i in range(size)}
        before = dict(Counter(paper.values()))
        paper["S01"] = 2
        print(json.dumps({"learners": size, "copies_before": before,
                          "copies_after_S01_moves_1_to_2": dict(Counter(paper.values())),
                          "family_deliveries": size, "group_codes": len(set(paper.values()))}))


def probe(owner: TestClient, family: TestClient, output: Path) -> None:
    projects = [prepare(owner, level) for level in (1, 2, 3)]
    links = [issue_link(owner, project) for project in projects]
    assert len(set(links)) == 3
    for level, (project, link) in enumerate(zip(projects, links, strict=True), 1):
        page, pdf = family.get(link), family.get(f"{link}/pack.pdf")
        expect(page, 200)
        expect(pdf, 200)
        assert f"Twinkle L{level}" in page.text and pdf.content.startswith(b"%PDF")
        assert f"_Level{level}_" in pdf.headers["content-disposition"]
        (output / f"twinkle-level-{level}.pdf").write_bytes(pdf.content)
        expect(family.get(project), 401)
        expect(family.delete(f"{project}/share-link"), 401)
        print(f"level={level} guest_share=200 pdf=200 guest_project=401 guest_revoke=401")
    other = prepare(family, 1, "private_research")
    expect(family.post(f"{other}/share-link", json={"expires_in_days": 1}), 403)
    expect(owner.get(other), 403)
    print("private_research_share=403 wrong_owner_project=403")
    with patch("app.core.share_link._utc_now", return_value=datetime.now(UTC) + timedelta(days=2)):
        expect(family.get(links[0]), 410)
        expect(family.get(f"{links[0]}/pack.pdf"), 410)
    print("simulated_clock_plus_2_days ttl=1_day page=410 pdf=410")
    new_link = issue_link(owner, projects[0])
    assert new_link != links[0]
    expect(family.get(links[0]), 410)
    expect(family.get(f"{links[0]}/pack.pdf"), 410)
    print("L1_rotation old_page=410 old_pdf=410 replacement_scope=whole_L1_group")
    for project, link in zip(projects, [new_link, *links[1:]], strict=True):
        expect(owner.delete(f"{project}/share-link"), 200)
        expect(family.get(link), 410)
        expect(family.get(f"{link}/pack.pdf"), 410)
    print("after_workshop revoked_levels=3 fresh_page=410 fresh_pdf=410")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New scratch directory for synthetic projects")
    root = parser.parse_args().output.resolve()
    root.mkdir(parents=True)
    os.environ.update(DATA_DIR=str(root), SQLITE_PATH=str(root / "probe.db"),
                      ENVIRONMENT="development", PUBLIC_DEPLOYMENT="false")
    from app.main import app
    from PIL import __version__ as pillow_version

    print(f"{platform.system()} Python {platform.python_version()} music21={version('music21')} Pillow={pillow_version}")
    assignments()
    with TestClient(app) as owner, TestClient(app) as family:
        probe(owner, family, root)


if __name__ == "__main__":
    main()
