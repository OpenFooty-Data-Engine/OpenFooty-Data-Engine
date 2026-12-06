import time
from pathlib import Path
from typing import Any, Callable, Dict, List

# Assuming necessary constants and imports like REQUEST_GAP_SECONDS are available or defined nearby
# For compilation validation, we assume necessary imports from the context are available or mock them if needed for structure.
# We must reuse GoalClient from src/openfooty/goal_api_fixture_collection.py
from src.openfooty.goal_api_fixture_collection import GoalClient

# Placeholder for REQUEST_GAP_SECONDS if not defined in context
REQUEST_GAP_SECONDS = 1.0

def probe_goal_api_history(api_key: str, output: Path, home_team_id: int, away_team_id: int, opener: Any = None, sleep: Callable[[float], None] = time.sleep, gap: float = REQUEST_GAP_SECONDS) -> Dict[str, Any]:
    """Probes the Goal API history for specific team results and statistics."""
    
    client = GoalClient(api_key, output, cap=4, opener=opener, sleep=sleep, gap=gap)
    
    paths_to_check = [
        f"/teams/{home_team_id}/results",
        f"/teams/{away_team_id}/results",
        f"/teams/{home_team_id}/statistics",
        f"/teams/{away_team_id}/statistics"
    ]
    
    results: List[tuple[str, dict[str, Any]]] = []
    
    for path in paths_to_check:
        if client.stopped:
            break
        
        response = client.get_json(path)
        
        if response is None:
            break
        
        results.append((path, response))

    return {
        "results": results,
        "requests": client.requests,
        "manifest": client.manifest,
        "stopped": client.stopped,
        "stop_reason": client.stop_reason
    }
