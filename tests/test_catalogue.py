from pathlib import Path

import pytest

from openfooty.catalogue import load_competitions


def test_load_registered_openfootball_competitions():
    project_root = Path(__file__).resolve().parents[1]
    catalogue = load_competitions(project_root / "config" / "openfootball_competitions.toml")
    entries = catalogue["competitions"]
    assert len(entries) == 9
    assert {entry["competition_id"] for entry in entries} == {
        "eng-pl", "de-bundesliga", "es-laliga", "it-serie-a", "it-serie-b",
        "fr-ligue-1", "eng-championship", "nl-eredivisie", "pt-primeira-liga",
    }


def test_reject_catalogue_path_traversal(tmp_path):
    path = tmp_path / "unsafe.toml"
    path.write_text(
        'source_id = "test"\nrepository = "owner/repo"\nref = "main"\n'
        '[[competitions]]\ncompetition_id = "x"\nname = "X"\n'
        'country = "Xland"\nseason_id = "x:2026"\npath = "../secret.json"\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Unsafe source path"):
        load_competitions(path)
