"""Rows for the block templates, as plain functions you can also call from views and templates.

Everything here is pure Python on top of ``gunsnprices``; the blocks in :mod:`wagtail_gunsnprices.blocks` only
collect the editor's input and hand it to these functions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional, Union

from gunsnprices import Caliber, ProductInfo, cost_per_round, find_calibers, parse_title, rounds_per_box

from .calibers import get_caliber, type_label

Number = Union[int, float, Decimal, str]


def _money_prefix(currency: str) -> str:
    c = (currency or "$").strip() or "$"
    return c + " " if c.isalpha() and len(c) >= 2 else c


def format_money(value: Number, currency: str = "$") -> str:
    """``1234.5`` -> ``"$1,234.50"``; a currency code gets a space: ``"EUR 18.99"``."""
    return _money_prefix(currency) + "{:,.2f}".format(float(value))


def format_per_round(value: Number, currency: str = "$") -> str:
    """Cost per round: ``"$0.38"``, or three decimals below ten cents (``"$0.066"``)."""
    v = float(value)
    return _money_prefix(currency) + ("{:.3f}" if v < 0.1 else "{:.2f}").format(v)


def format_count(value: int) -> str:
    """``1000`` -> ``"1,000"``."""
    return "{:,}".format(int(value))


# ---------------------------------------------------------------- caliber table


@dataclass
class CaliberRow:
    id: str
    name: str
    type: str
    type_label: str
    #: GunsNPrices price comparison page for this caliber, "" when there is none
    url: str


def caliber_rows(ids: Iterable[str]) -> List[CaliberRow]:
    """One row per caliber id (or spelling), in the given order; unknown values are skipped."""
    rows: List[CaliberRow] = []
    seen = set()
    for value in ids or []:
        c = get_caliber(value)
        if c is None or c.id in seen:
            continue
        seen.add(c.id)
        rows.append(CaliberRow(id=c.id, name=c.name, type=c.type, type_label=type_label(c.type), url=c.url))
    return rows


# ---------------------------------------------------------------- cost per round


@dataclass
class CostPerRound:
    title: str
    price: float
    rounds: Optional[int]
    cost_per_round: Optional[float]
    caliber: Optional[Caliber]
    currency: str

    @property
    def price_display(self) -> str:
        return format_money(self.price, self.currency)

    @property
    def rounds_display(self) -> str:
        return format_count(self.rounds) if self.rounds else ""

    @property
    def cost_per_round_display(self) -> str:
        return format_per_round(self.cost_per_round, self.currency) if self.cost_per_round is not None else ""


def cost_per_round_data(
    price: Number, rounds: Optional[int] = None, title: str = "", currency: str = "$"
) -> CostPerRound:
    """Cost per round for a box price.

    ``rounds`` wins when given; otherwise the round count is read from the title (``"50rd"``, ``"1000 Rounds"``,
    ``"Box of 20"``). The caliber is also read from the title, if there is one.
    """
    title = (title or "").strip()
    count = int(rounds) if rounds else (rounds_per_box(title) if title else None)
    price_f = float(price)
    cpr = cost_per_round(price_f, count) if count else None
    calibers = find_calibers(title) if title else []
    return CostPerRound(
        title=title,
        price=price_f,
        rounds=count,
        cost_per_round=cpr,
        caliber=calibers[0] if calibers else None,
        currency=currency or "$",
    )


# ---------------------------------------------------------------- firearm specs


@dataclass
class SpecRow:
    key: str
    label: str
    value: str
    #: link for the value (the caliber's price comparison page), "" when there is none
    url: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FirearmSpecs:
    title: str
    info: ProductInfo
    rows: List[SpecRow]

    @property
    def recognized(self) -> bool:
        """True when the title gave at least one spec beyond the firearm/ammo guess."""
        return any(r.key not in ("kind", "price") for r in self.rows)


def firearm_specs(
    title: str,
    brand: Optional[str] = None,
    mpn: str = "",
    price: Optional[Number] = None,
    currency: str = "$",
    link_calibers: bool = True,
) -> FirearmSpecs:
    """Labelled spec rows for a product title: type, brand, model, configuration, features, caliber, capacity,
    barrel length, and for ammo rounds per box and cost per round."""
    title = (title or "").strip()
    info = parse_title(
        title, brand=(brand or "").strip() or None, mpn=(mpn or "").strip(), price=float(price) if price not in (None, "") else None
    )
    rows: List[SpecRow] = [SpecRow("kind", "Type", "Ammo" if info.kind == "ammo" else "Firearm")]
    if info.brand:
        rows.append(SpecRow("brand", "Brand", info.brand))
    if info.model:
        rows.append(SpecRow("model", "Model", info.model.model))
        if info.model.configs:
            rows.append(SpecRow("configs", "Configuration", ", ".join(info.model.configs)))
        if info.model.features:
            rows.append(SpecRow("features", "Features", ", ".join(info.model.features)))
    if info.calibers:
        only = info.calibers[0] if len(info.calibers) == 1 else None
        rows.append(
            SpecRow(
                "caliber",
                "Calibers" if len(info.calibers) > 1 else "Caliber",
                " / ".join(c.name for c in info.calibers),
                url=only.url if (link_calibers and only and only.url) else "",
            )
        )
    if info.capacity:
        rows.append(SpecRow("capacity", "Capacity", "%d rounds" % info.capacity))
    if info.barrel_length:
        rows.append(SpecRow("barrel", "Barrel", '%g"' % info.barrel_length))
    if info.rounds:
        rows.append(SpecRow("rounds", "Rounds per box", format_count(info.rounds)))
    if price not in (None, ""):
        rows.append(SpecRow("price", "Price", format_money(price, currency)))
    if info.cost_per_round is not None:
        rows.append(SpecRow("cpr", "Cost per round", format_per_round(info.cost_per_round, currency)))
    return FirearmSpecs(title=title, info=info, rows=rows)
