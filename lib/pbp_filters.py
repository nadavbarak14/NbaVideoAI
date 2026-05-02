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
