import time
from pathlib import Path
from typing import Any, Dict, Optional, Callable

# Assuming GoalClient is available for import as per task description
# In a real scenario, this import would need to be verified against the actual project structure.
from goal_api_fixture_collection import GoalClient

REQUEST_GAP_SECONDS = 6

def probe_goal_api_history(
    api_key: str,
    output_dir: Path,
    home_team_id: int,
    away_team_id: int,
    *, 
    opener: Optional[Callable] = None,
    sleep: Callable = time.sleep,
    gap: int = REQUEST_GAP_SECONDS
) -> Dict[str, Any]:
    """Probes goal API history for specific team results and statistics.

    Args:
        api_key: API key for the goal API.
        output_dir: Directory to save results.
        home_team_id: ID of the home team.
        away_team_id: ID of the away team.
        opener: Custom opener function (e.g., urlopen).
        sleep: Sleep function.
        gap: Minimum gap between requests in seconds.

    Returns:
        A report dictionary containing request metrics and endpoint summaries.
    """
    if opener is None: 
        # Use default time.sleep if no custom opener is provided, though GoalClient might handle this internally.
        opener = time.sleep 

    # Instantiate GoalClient with specified parameters
    client = GoalClient(
        path=output_dir,
        cap=4,
        opener=opener,
        sleep=sleep,
        gap=gap
    )

    endpoints = [
        f"/teams/{home_team_id}/results",
        f"/teams/{away_team_id}/results",
        f"/teams/{home_team_id}/statistics",
        f"/teams/{away_team_id}/statistics"
    ]

    response_summaries: Dict[str, Dict[str, Any]] = {}
    stopped = False
    stop_reason = "Completed all endpoints"

    for endpoint in endpoints:
        if client.stopped:
            stopped = True
            stop_reason = "Client stopped before reaching endpoint: " + endpoint
            break

        try:
            # Call client.get_json() in the exact required order
            response = client.get_json(endpoint)
            
            if response is None:
                stopped = True
                stop_reason = f"Received None response for endpoint: {endpoint}"
                break

            # Generate summary: top-level keys/data type/count only
            summary = {
                "keys": list(response.keys()),
                "data_type": type(response).__name__,
                "count": len(response) if isinstance(response, dict) else 1 # Simple count approximation
            }
            response_summaries[endpoint] = summary

        except Exception as e:
            stopped = True
            stop_reason = f"Error processing endpoint {endpoint}: {type(e).__name__}"
            break

    return {
        "requests": client.requests,
        "manifest": client.manifest, # In-memory manifest
        "stopped": stopped,
        "stop_reason": stop_reason,
        "endpoint_summaries": response_summaries
    }