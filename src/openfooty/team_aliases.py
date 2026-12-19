"""Deterministic team-name resolution against the approved identity registry.

Resolution is exact after Unicode, punctuation and legal-suffix normalisation.
When an exact alias is unavailable, a unique token-subset match within the
requested competition is accepted. Ambiguous names stay unresolved.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any, Mapping

LEGAL_TOKENS = frozenset({
    "fc", "afc", "cf", "sc", "ac", "club", "calcio", "srl", "ss", "ssc",
    "as", "us", "cd", "ud", "rc", "rcd", "sd", "ca", "ec", "se", "spa",
    "fbc", "acs", "pol", "ks", "fk", "nk", "sk", "if", "bk", "ff", "aif",
    "aik", "boldklub", "sl", "sad", "futebol", "clube", "cp", "cs", "csa",
    "aaa", "lda", "sa", "sport", "sports", "football",
})
STOPWORDS = frozenset({
    "de", "del", "do", "da", "dos", "das", "la", "le", "les", "the", "of",
    "and", "y", "e", "el", "los", "las", "di", "van", "von", "der", "den",
})


def name_tokens(value: object) -> tuple[str, ...]:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return tuple(
        token
        for token in re.findall(r"[a-z0-9]+", text.casefold())
        if token not in LEGAL_TOKENS and token not in STOPWORDS
    )


def name_key(value: object) -> str:
    return "".join(name_tokens(value))


class TeamAliasIndex:
    """Read-only alias index built from a validated identity-registry snapshot."""

    def __init__(self, payload: Mapping[str, Any]):
        self._exact: dict[str, set[str]] = defaultdict(set)
        self._by_competition: dict[str, list[tuple[frozenset[str], str, str]]] = defaultdict(list)
        self._competitions_by_team: dict[str, set[str]] = defaultdict(set)
        self._source_ids_by_team: dict[str, set[str]] = defaultdict(set)
        self._names_by_team: dict[str, str] = {}

        for team in payload.get("canonical_teams") or []:
            team_id = str(team.get("canonical_team_id") or "")
            name = str(team.get("canonical_name") or "")
            if not team_id or not name:
                continue
            self._names_by_team[team_id] = name
            self._source_ids_by_team[team_id].add(team_id)
            self._add_exact(name, team_id)

        for alias in payload.get("alias_evidence") or []:
            if alias.get("decision_status") != "accepted":
                continue
            team_id = str(alias.get("canonical_team_id") or "")
            if team_id:
                self._add_exact(str(alias.get("alias") or ""), team_id)

        for link in payload.get("source_links") or []:
            if link.get("link_status") != "approved":
                continue
            team_id = str(link.get("canonical_team_id") or "")
            source_team_id = str(link.get("source_team_id") or "")
            if not team_id:
                continue
            if source_team_id:
                self._source_ids_by_team[team_id].add(source_team_id)
            self._add_exact(str(link.get("observed_team_name") or ""), team_id)

        for membership in payload.get("team_competition_memberships") or []:
            if membership.get("membership_status") not in {"active", "confirmed"}:
                continue
            team_id = str(membership.get("canonical_team_id") or "")
            competition_id = str(membership.get("competition_id") or "")
            if team_id and competition_id:
                self._competitions_by_team[team_id].add(competition_id)

        for team_id, name in self._names_by_team.items():
            tokens = frozenset(name_tokens(name))
            if not tokens:
                continue
            competitions = self._competitions_by_team.get(team_id) or {""}
            for competition_id in competitions:
                self._by_competition[competition_id].append((tokens, team_id, name))

    def _add_exact(self, name: str, team_id: str) -> None:
        key = name_key(name)
        if key:
            self._exact[key].add(team_id)

    @classmethod
    def from_path(cls, path: str | Path) -> "TeamAliasIndex":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def canonical_name(self, team_id: str) -> str:
        return self._names_by_team.get(team_id, "")

    def source_ids(self, team_id: str) -> set[str]:
        return set(self._source_ids_by_team.get(team_id, {team_id}))

    def competitions(self, team_id: str) -> set[str]:
        return set(self._competitions_by_team.get(team_id, set()))

    def resolve(self, name: object, *, competition_id: str | None = None) -> tuple[str | None, str]:
        key = name_key(name)
        if not key:
            return None, "EMPTY_NAME"
        exact = self._exact.get(key) or set()
        if len(exact) == 1:
            return next(iter(exact)), "exact_alias"
        if exact and competition_id:
            scoped = {
                team_id for team_id in exact
                if competition_id in self._competitions_by_team.get(team_id, set())
            }
            if len(scoped) == 1:
                return next(iter(scoped)), "exact_alias_competition"
        if exact:
            return None, "AMBIGUOUS_EXACT_ALIAS"

        requested = frozenset(name_tokens(name))
        if not requested:
            return None, "EMPTY_NAME"
        candidates = {
            (team_id, canonical)
            for tokens, team_id, canonical in self._by_competition.get(competition_id or "", [])
            if requested <= tokens or tokens <= requested
        }
        if len(candidates) == 1:
            team_id, _ = next(iter(candidates))
            return team_id, "unique_token_subset"
        if candidates:
            return None, "AMBIGUOUS_TOKEN_SUBSET"
        return None, "UNMAPPED"
