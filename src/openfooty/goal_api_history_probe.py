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
    
    results: List[tuple[str, dict[str, Any]]] = []
    
    for path in paths_to_check:
        if client.stopped:
            break
        
        response = client.get_json(path)
        
        if response is None:
            break
        
        # Report data type/keys if not a list, otherwise count list items
        if isinstance(response.get('data'), list):
            data_summary = f"List of {len(response['data'])} items"
        else:
            data_summary = f"Type: {type(response.get('data')).__name__}, Keys: {list(response.get('data', {}).keys())}"
            
        results.append((path, {"data": response.get('data'), "summary": data_summary}))

    return {
        "results": results,
        "requests": client.requests,
        "manifest": client.manifest,
        "stopped": client.stopped,
        "stop_reason": client.stop_reason
    }
