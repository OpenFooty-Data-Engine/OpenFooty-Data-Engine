from openfooty.adapters.espn import normalize_event


def test_normalize_event_preserves_completed_scores():
    event = {
        'id': '90001',
        'date': '2026-11-20T19:00:00Z',
        'season': {'year': 2026},
        'competitions': [{
            'status': {'type': {'name': 'STATUS_FULL_TIME', 'state': 'post', 'completed': True}},
            'competitors': [
                {'homeAway': 'home', 'score': '2', 'team': {'id': '1', 'displayName': 'Home FC'}},
                {'homeAway': 'away', 'score': '1', 'team': {'id': '2', 'displayName': 'Away FC'}},
            ],
        }],
    }
    row = normalize_event(event, league_slug='eng.1', retrieved_at_utc='2026-11-21T00:00:00Z')
    assert row['home_score'] == '2'
    assert row['away_score'] == '1'
