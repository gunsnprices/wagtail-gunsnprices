"""Caliber choices for forms, model fields and blocks.

The list is the 293 calibers behind https://gunsnprices.com, shipped in the ``gunsnprices`` package. A caliber is
stored by its stable id (``"9x19mmparabellum"``); this module turns ids into :class:`gunsnprices.Caliber` objects
and builds Django-style choice lists. Plain Python, no Django needed.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Tuple, Union

from gunsnprices import Caliber, list_calibers, normalize_caliber

#: Display label for each caliber type, in the order groups are shown.
TYPE_LABELS: Dict[str, str] = {
    "handgun": "Handgun",
    "rifle": "Rifle",
    "rimfire": "Rimfire",
    "shotgun": "Shotgun",
    "muzzleloader": "Muzzleloader",
    "airgun": "Airgun",
}

Choice = Tuple[str, str]
GroupedChoice = Tuple[str, List[Choice]]
Types = Union[None, str, Iterable[str]]


@lru_cache(maxsize=None)
def _by_id() -> Dict[str, Caliber]:
    return {c.id: c for c in list_calibers()}


def _type_rank(caliber_type: str) -> int:
    return list(TYPE_LABELS).index(caliber_type) if caliber_type in TYPE_LABELS else len(TYPE_LABELS)


def _wanted(types: Types) -> Optional[set]:
    if types is None:
        return None
    wanted = {types} if isinstance(types, str) else set(types)
    unknown = wanted - set(TYPE_LABELS)
    if unknown:
        raise ValueError(
            "Unknown caliber type(s): %s. Known types: %s" % (", ".join(sorted(unknown)), ", ".join(TYPE_LABELS))
        )
    return wanted


def type_label(caliber_type: str) -> str:
    """``"handgun"`` -> ``"Handgun"``."""
    return TYPE_LABELS.get(caliber_type, caliber_type.capitalize())


def get_caliber(value: Optional[str]) -> Optional[Caliber]:
    """The caliber for a stored id (``"9x19mmparabellum"``) or any spelling (``"9mm Luger"``); ``None`` if unknown."""
    if not value:
        return None
    text = str(value).strip()
    caliber = _by_id().get(text)
    if caliber is None and text:
        caliber = normalize_caliber(text)
    return caliber


def calibers(types: Types = None) -> List[Caliber]:
    """All calibers sorted by type then name, optionally limited to some types (``"handgun"``, ``"rifle"`` ...)."""
    wanted = _wanted(types)
    items = [c for c in list_calibers() if wanted is None or c.type in wanted]
    items.sort(key=lambda c: (_type_rank(c.type), c.name.lower()))
    return items


def caliber_choices(types: Types = None, grouped: bool = False) -> Union[List[Choice], List[GroupedChoice]]:
    """Choices for a form field, model field or block: ``[(id, name), ...]``.

    With ``grouped=True`` the result is one optgroup per caliber type:
    ``[("Handgun", [(id, name), ...]), ("Rifle", [...]), ...]``.
    """
    items = calibers(types)
    if not grouped:
        return [(c.id, c.name) for c in items]
    groups: List[GroupedChoice] = []
    for c in items:
        label = type_label(c.type)
        if not groups or groups[-1][0] != label:
            groups.append((label, []))
        groups[-1][1].append((c.id, c.name))
    return groups
