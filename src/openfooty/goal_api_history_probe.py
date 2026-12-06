import time
from pathlib import Path
from typing import Any, Callable, Dict, List

from .goal_api_fixture_collection import GoalClient, REQUEST_GAP_SECONDS

def probe_goal_api_history(api_key: str, output: Path, home_team_id: str, away_team_id: str, opener: Any = None, sleep: Callable[[float], None] = time.sleep, gap: float = REQUEST_GAP_SECONDS) -> Dict[str, Any]:
    """Probes the Goal API history for specific team results and statistics."""
    
    client = GoalClient(api_key, output, cap=4, opener=opener, sleep=sleep, gap=gap)
    
    paths_to_check = [
        f"/teams/{home_team_id}/results",
        f"/teams/{away_team_id}/results",
        f"/teams/{home_team_id}/statistics",
        f"/teams/{away_team_id}/statistics"
    ]
    
    results: List[Dict[str, Any]] = []
    
    for path in paths_to_check:
        if client.stopped:
            break
        
        response = client.get_json(path)
        
        if response is None:
            break
        
        data = response.get('data')
        top_level_keys = sorted(list(data.keys())) if isinstance(data, dict) else []
        data_type = type(data).__name__ if data is not None else "missing"
        data_count = len(data) if isinstance(data, (list, dict)) else None

        results.append({
            "path": path,
            "top_level_keys": top_level_keys,
            "data_type": data_type,
            "data_count": data_count
        })

    return {
        "results": results,
        "requests": client.requests,
        "manifest": client.manifest,
        "stopped": client.stopped,
        "stop_reason": client.stop_reason
    }
