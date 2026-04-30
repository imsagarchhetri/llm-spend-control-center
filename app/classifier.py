"""Request complexity classifier -> routing tier (1=cheap, 2=mid, 3=strong).

A lightweight heuristic on prompt length, instruction verbs, and risk tags. The
architecture (how the tier drives routing/budget) matters more than perfect ML;
swap this for a trained scikit-learn model behind the same interface.
"""
from __future__ import annotations

import re

from .registry import OVERRIDES

REASONING = re.compile(r"\b(analyz|reason|compare|evaluate|plan|diagnose|"
                       r"strateg|debug|critique|prove|root cause)\w*", re.I)
SIMPLE = re.compile(r"\b(extract|format|list|convert|translate|tag|label|"
                    r"classify)\w*", re.I)


def classify_tier(prompt: str, feature: str, risk: str = "low") -> int:
    if feature in OVERRIDES:
        return OVERRIDES[feature]
    if risk == "high":
        return 3
    if REASONING.search(prompt) or len(prompt) > 1200:
        return 3
    if SIMPLE.search(prompt) and len(prompt) < 400:
        return 1
    return 2
