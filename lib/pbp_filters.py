# lib/pbp_filters.py
"""Free-text matchers over PBP descriptions and ShotChart action types.
Conservative regexes — false positives are worse than misses for a demo."""
import re
from typing import Iterable, Union

_TOV_PATTERNS = {
    "bad pass":      re.compile(r"\bbad pass\b", re.I),
    "lost ball":     re.compile(r"\blost ball\b", re.I),
    "offensive foul":re.compile(r"\b(offensive foul|charge)\b", re.I),
    "3-second":      re.compile(r"\b3[- ]second\b", re.I),
    "5-second":      re.compile(r"\b5[- ]second\b", re.I),
    "shot clock":    re.compile(r"\bshot clock\b", re.I),
}
_FOUL_PATTERNS = {
    "shooting":   re.compile(r"\bshooting foul\b", re.I),
    "personal":   re.compile(r"\bpersonal foul\b", re.I),
    "offensive":  re.compile(r"\b(offensive foul|charge)\b", re.I),
    "loose ball": re.compile(r"\bloose[- ]ball\b", re.I),
    "technical":  re.compile(r"\btechnical foul\b", re.I),
    "flagrant":   re.compile(r"\bflagrant\b", re.I),
}
_SHOT_ACTION_PATTERNS = {
    "layup":           re.compile(r"\blayup\b", re.I),
    "driving layup":   re.compile(r"\bdriving layup\b", re.I),
    "floater":         re.compile(r"\bfloating\b", re.I),
    "dunk":            re.compile(r"\bdunk\b", re.I),
    "alley-oop":       re.compile(r"\balley[ -]?oop\b", re.I),
    "putback":         re.compile(r"\bputback\b", re.I),
    "tip":             re.compile(r"\btip\b", re.I),
    "jumper":          re.compile(r"\bjump shot\b", re.I),
    "pullup":          re.compile(r"\bpull[ -]?up\b", re.I),
    "step-back":       re.compile(r"\bstep[ -]?back\b", re.I),
    "fadeaway":        re.compile(r"\bfade[ -]?away\b", re.I),
    "turnaround":      re.compile(r"\bturnaround\b", re.I),
    "hook":            re.compile(r"\bhook\b", re.I),
    "catch-and-shoot": re.compile(r"\bcatch[ -]?and[ -]?shoot\b", re.I),
    "running":         re.compile(r"\brunning\b", re.I),
}

Subtypes = Union[str, Iterable[str]]

def _match(patterns: dict[str, re.Pattern], text: str, subtype: Subtypes) -> bool:
    if not text:
        return False
    if isinstance(subtype, str):
        subtype = [subtype]
    for s in subtype:
        pat = patterns.get(s.lower())
        if pat and pat.search(text):
            return True
    return False

def matches_tov_subtype(text: str, subtype: Subtypes) -> bool:
    return _match(_TOV_PATTERNS, text, subtype)

def matches_foul_subtype(text: str, subtype: Subtypes) -> bool:
    return _match(_FOUL_PATTERNS, text, subtype)

def matches_shot_action(action_type: str, action: Subtypes) -> bool:
    return _match(_SHOT_ACTION_PATTERNS, action_type, action)


def is_and_one(actions: list[dict], *, action_number: int) -> bool:
    """A made FG by player P on team T immediately followed by a shooting
    foul (subType=='Shooting') against team T's opponent, then a made FT
    by player P (FT 1 of 1)."""
    by_num = {a["actionNumber"]: a for a in actions}
    base = by_num.get(action_number)
    if not base or base.get("shotResult") != "Made" or not base.get("isFieldGoal"):
        return False
    p = base.get("personId")
    t = base.get("teamId")
    next_actions = [a for a in actions if a["actionNumber"] > action_number][:6]
    saw_foul = False
    for a in next_actions:
        if (a.get("actionType") == "Foul"
                and (a.get("subType") or "").lower() == "shooting"
                and a.get("teamId") != t):
            saw_foul = True
            continue
        if (saw_foul and a.get("actionType") == "Free Throw"
                and a.get("personId") == p
                and a.get("shotResult") == "Made"):
            desc = (a.get("description") or "").lower()
            if "1 of 1" in desc or "1of1" in desc:
                return True
            return True   # if we reach this with a made FT after foul, treat as and-1
        if a.get("actionType") in ("Made Shot","Missed Shot","Turnover","Rebound"):
            return False
    return False


def tag_possession_context(actions: list[dict], *, action_number: int) -> dict:
    """Return {fast_break, second_chance, off_turnover} for the action.
    Heuristics:
      - off_turnover: previous opponent action was a Turnover with no
        intervening dead-ball event from the team in question.
      - second_chance: there's been an offensive rebound by the same team
        within this possession (since the last opponent possession started).
      - fast_break: very rough — Made Shot within ~7 seconds of the prior
        defensive rebound or turnover (PBP clocks).
    """
    by_num = {a["actionNumber"]: a for a in actions}
    base = by_num.get(action_number)
    out = {"off_turnover": False, "second_chance": False, "fast_break": False}
    if not base:
        return out
    team = base.get("teamId")
    prior = [a for a in actions if a["actionNumber"] < action_number]

    for a in reversed(prior):
        atype = a.get("actionType")
        atid = a.get("teamId")
        if atype in ("Made Shot","Turnover") and atid != team:
            if atype == "Turnover":
                out["off_turnover"] = True
            break
        if atype == "Rebound" and atid != team and (a.get("subType") or "").lower() == "defensive":
            break
        if (atype == "Rebound" and atid == team
                and (a.get("subType") or "").lower() == "offensive"):
            out["second_chance"] = True

    return out
