from pathlib import Path


def test_layer4_completion_checklist_records_open_requirements():
    path = (
        Path(__file__).resolve().parents[1]
        / "docs/LAYER4_COMPLETION_CHECKLIST.md"
    )
    text = path.read_text(encoding="utf-8")
    assert "Status: IN PROGRESS" in text
    assert "Upcoming fixtures collected from verified sources" in text
    assert "Source provenance preserved" in text
    assert "Conflicting kickoff information flagged" in text
    assert "AFCON 2027" in text
    assert "Matchday 24" in text
    assert "Football.TXT" in text
    assert "11footy" in text
    assert "11/11" in text
    assert "51 kickoff differences" in text
    assert "55 status gaps" in text
    assert "all five source files" in text
    assert "917 future-date candidates" in text
    assert "No permission requests or third-party outreach are sent." in text
