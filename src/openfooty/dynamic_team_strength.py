"""Football-adapted dynamic team-strength estimation (experimental).

A Poisson goal model with a Laplace (extended-Kalman) update. Each verified
match updates the home and away attack and defence strengths, the league
baseline and home advantage. The module is deliberately independent of the
prediction pipeline: it produces timestamped state snapshots that the app may
consume as an experimental input and compare against the static model.

This is not a textbook linear Kalman filter. The observation is a pair of goal
counts with a log-linear rate, so the state is updated with the gradient and
Hessian of the Poisson log-likelihood around the current estimate.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

STATE_VERSION = "dynamic-team-strength-v1"
LEAGUE_MU_PRIOR = 0.25
HOME_ADVANTAGE_PRIOR = 0.20
ATTACK_PRIOR = 0.0
DEFENSE_PRIOR = 0.0
INITIAL_TEAM_VARIANCE = 0.30
INITIAL_LEAGUE_VARIANCE = 0.10
INITIAL_HOME_VARIANCE = 0.10
PROCESS_NOISE = 0.02
MIN_VARIANCE = 1e-4
MAX_RATE = 6.0


@dataclass
class TeamStrength:
    attack: float = ATTACK_PRIOR
    defense: float = DEFENSE_PRIOR
    attack_variance: float = INITIAL_TEAM_VARIANCE
    defense_variance: float = INITIAL_TEAM_VARIANCE
    matches: int = 0
    updated_at_utc: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "attack": round(self.attack, 6),
            "defense": round(self.defense, 6),
            "attack_variance": round(self.attack_variance, 6),
            "defense_variance": round(self.defense_variance, 6),
            "matches": self.matches,
            "updated_at_utc": self.updated_at_utc,
        }


@dataclass
class DynamicTeamStrengthState:
    teams: dict[str, TeamStrength] = field(default_factory=dict)
    league_mu: float = LEAGUE_MU_PRIOR
    league_variance: float = INITIAL_LEAGUE_VARIANCE
    home_advantage: float = HOME_ADVANTAGE_PRIOR
    home_variance: float = INITIAL_HOME_VARIANCE
    updates: list[dict[str, Any]] = field(default_factory=list)
    updated_at_utc: str | None = None

    def team(self, team_id: str) -> TeamStrength:
        if team_id not in self.teams:
            self.teams[team_id] = TeamStrength()
        return self.teams[team_id]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _rate(log_rate: float) -> float:
    return min(MAX_RATE, math.exp(max(-MAX_RATE, log_rate)))


def _clamp_variance(value: float) -> float:
    return max(MIN_VARIANCE, float(value))


def update_with_match(
    state: DynamicTeamStrengthState,
    *,
    home_team_id: str,
    away_team_id: str,
    home_goals: int,
    away_goals: int,
    weight: float = 1.0,
    match_id: str | None = None,
    kickoff_at_utc: str | None = None,
    updated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Apply one verified result and return the audit entry."""
    if not 0.0 < weight <= 1.0:
        raise ValueError("observation weight must be in (0, 1]")
    if home_goals < 0 or away_goals < 0:
        raise ValueError("goals must be non-negative")

    home = state.team(home_team_id)
    away = state.team(away_team_id)

    home.attack_variance = _clamp_variance(home.attack_variance + PROCESS_NOISE)
    home.defense_variance = _clamp_variance(home.defense_variance + PROCESS_NOISE)
    away.attack_variance = _clamp_variance(away.attack_variance + PROCESS_NOISE)
    away.defense_variance = _clamp_variance(away.defense_variance + PROCESS_NOISE)
    state.league_variance = _clamp_variance(state.league_variance + PROCESS_NOISE)
    state.home_variance = _clamp_variance(state.home_variance + PROCESS_NOISE)

    # State order: mu, home advantage, home attack, home defence, away attack, away defence.
    theta = [
        state.league_mu,
        state.home_advantage,
        home.attack,
        home.defense,
        away.attack,
        away.defense,
    ]
    covariance = [
        state.league_variance,
        state.home_variance,
        home.attack_variance,
        home.defense_variance,
        away.attack_variance,
        away.defense_variance,
    ]

    home_rate = _rate(theta[0] + theta[1] + theta[2] - theta[5])
    away_rate = _rate(theta[0] + theta[4] - theta[3])
    home_rate = max(0.01, home_rate)
    away_rate = max(0.01, away_rate)

    # Poisson score for x goals: d/dtheta = (x/rate - 1) * d(rate)/dtheta,
    # and d(rate)/dtheta = rate * indicator. The Hessian is -x/rate^2 * rate^2
    # = -x for the same indicator, so the Fisher information uses rate.
    gradient = [0.0] * 6
    fisher = [[0.0] * 6 for _ in range(6)]
    for goals, rate, indicators in (
        (home_goals, home_rate, {0: 1.0, 1: 1.0, 2: 1.0, 5: -1.0}),
        (away_goals, away_rate, {0: 1.0, 4: 1.0, 3: -1.0}),
    ):
        for index, sign in indicators.items():
            gradient[index] += (goals - rate) * sign
            for other, other_sign in indicators.items():
                fisher[index][other] += rate * sign * other_sign

    posterior_precision = []
    for index in range(6):
        row = [weight * fisher[index][other] for other in range(6)]
        row[index] += 1.0 / covariance[index]
        posterior_precision.append(row)
    posterior_covariance = _invert(posterior_precision)

    updated = []
    for index in range(6):
        delta = weight * sum(posterior_covariance[index][other] * gradient[other] for other in range(6))
        updated.append(theta[index] + max(-0.5, min(0.5, delta)))

    state.league_mu = updated[0]
    state.home_advantage = updated[1]
    home.attack = updated[2]
    home.defense = updated[3]
    away.attack = updated[4]
    away.defense = updated[5]
    state.league_variance = _clamp_variance(posterior_covariance[0][0])
    state.home_variance = _clamp_variance(posterior_covariance[1][1])
    home.attack_variance = _clamp_variance(posterior_covariance[2][2])
    home.defense_variance = _clamp_variance(posterior_covariance[3][3])
    away.attack_variance = _clamp_variance(posterior_covariance[4][4])
    away.defense_variance = _clamp_variance(posterior_covariance[5][5])

    stamp = updated_at_utc or _now()
    home.matches += 1
    away.matches += 1
    home.updated_at_utc = stamp
    away.updated_at_utc = stamp
    state.updated_at_utc = stamp

    entry = {
        "match_id": match_id,
        "kickoff_at_utc": kickoff_at_utc,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "weight": weight,
        "expected_home_goals": round(home_rate, 6),
        "expected_away_goals": round(away_rate, 6),
        "home_innovation": round(home_goals - home_rate, 6),
        "away_innovation": round(away_goals - away_rate, 6),
        "updated_at_utc": stamp,
    }
    state.updates.append(entry)
    return entry


def build_state_snapshot(
    observations: Iterable[Mapping[str, Any]],
    *,
    as_of_utc: str | None = None,
    updated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Build a chronological state snapshot from verified observations.

    Observations must supply home_team_id, away_team_id, home_goals, away_goals
    and kickoff_at_utc. Observations after as_of_utc are excluded.
    """
    state = DynamicTeamStrengthState()
    ordered = sorted(
        (observation for observation in observations if _observation_included(observation, as_of_utc)),
        key=lambda observation: observation.get("kickoff_at_utc") or "",
    )
    for observation in ordered:
        update_with_match(
            state,
            home_team_id=str(observation["home_team_id"]),
            away_team_id=str(observation["away_team_id"]),
            home_goals=int(observation["home_goals"]),
            away_goals=int(observation["away_goals"]),
            weight=float(observation.get("weight") or 1.0),
            match_id=observation.get("match_id"),
            kickoff_at_utc=observation.get("kickoff_at_utc"),
            updated_at_utc=updated_at_utc,
        )

    snapshot = state_snapshot_payload(state, updated_at_utc=updated_at_utc)
    return snapshot


def _observation_included(observation: Mapping[str, Any], as_of_utc: str | None) -> bool:
    if as_of_utc is None:
        return True
    kickoff = observation.get("kickoff_at_utc")
    return bool(kickoff) and kickoff <= as_of_utc


def state_snapshot_payload(
    state: DynamicTeamStrengthState, *, updated_at_utc: str | None = None
) -> dict[str, Any]:
    stamp = updated_at_utc or state.updated_at_utc or _now()
    payload = {
        "state_version": STATE_VERSION,
        "updated_at_utc": stamp,
        "league_mu": round(state.league_mu, 6),
        "league_variance": round(state.league_variance, 6),
        "home_advantage": round(state.home_advantage, 6),
        "home_variance": round(state.home_variance, 6),
        "teams": {
            team_id: strength.to_dict()
            for team_id, strength in sorted(state.teams.items())
        },
        "updates": list(state.updates),
    }
    payload["snapshot_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return payload


def _invert(matrix: list[list[float]]) -> list[list[float]]:
    size = len(matrix)
    augmented = [row[:] + [1.0 if i == j else 0.0 for j in range(size)] for i, row in enumerate(matrix)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            augmented[pivot][column] = 1e-12
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        augmented[column] = [value / divisor for value in augmented[column]]
        for row in range(size):
            if row == column:
                continue
            factor = augmented[row][column]
            augmented[row] = [
                value - factor * pivot_value
                for value, pivot_value in zip(augmented[row], augmented[column])
            ]
    return [row[size:] for row in augmented]
