"""StreamField blocks: caliber tables, cost per round, firearm spec tables, and caliber choice blocks."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError

from .calibers import Types, caliber_choices
from .specs import caliber_rows, cost_per_round_data, firearm_specs

__all__ = [
    "CaliberChoiceBlock",
    "CaliberMultipleChoiceBlock",
    "CaliberTableBlock",
    "CostPerRoundBlock",
    "FirearmSpecsBlock",
]


class CaliberChoiceBlock(blocks.ChoiceBlock):
    """One caliber, stored by its GunsNPrices id. ``types=["handgun", "rifle"]`` limits the list."""

    def __init__(self, types: Types = None, **kwargs):
        self.caliber_types = types
        kwargs.setdefault("choices", caliber_choices(types=types, grouped=True))
        super().__init__(**kwargs)

    def deconstruct(self):
        # Reference this class instead of freezing the 293 choices into every migration.
        args, kwargs = self._constructor_args
        return ("wagtail_gunsnprices.blocks.%s" % type(self).__name__, list(args), dict(kwargs))


class CaliberMultipleChoiceBlock(blocks.MultipleChoiceBlock):
    """Several calibers, stored as a list of GunsNPrices ids."""

    def __init__(self, types: Types = None, **kwargs):
        self.caliber_types = types
        kwargs.setdefault("choices", caliber_choices(types=types, grouped=True))
        super().__init__(**kwargs)

    def deconstruct(self):
        args, kwargs = self._constructor_args
        return ("wagtail_gunsnprices.blocks.%s" % type(self).__name__, list(args), dict(kwargs))


class CaliberTableBlock(blocks.StructBlock):
    """A table of calibers with their type and a link to the GunsNPrices ammo price page."""

    heading = blocks.CharBlock(required=False, help_text="Optional heading shown above the table.")
    calibers = CaliberMultipleChoiceBlock(
        help_text="Pick one or more calibers. Hold Ctrl (Cmd on a Mac) to select several."
    )
    show_type = blocks.BooleanBlock(
        required=False, default=True, label="Show type", help_text="Add a column with the caliber type (handgun, rifle, ...)."
    )
    link_prices = blocks.BooleanBlock(
        required=False,
        default=True,
        label="Link to prices",
        help_text="Link each caliber to its ammo price comparison page on gunsnprices.com.",
    )

    class Meta:
        icon = "table"
        label = "Caliber table"
        template = "wagtail_gunsnprices/blocks/caliber_table.html"

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        context["rows"] = caliber_rows(value.get("calibers") or [])
        return context


class CostPerRoundBlock(blocks.StructBlock):
    """Price and rounds per box (or an ammo title to read them from) -> cost per round."""

    title = blocks.CharBlock(
        required=False,
        label="Ammo",
        help_text='Listing title, e.g. "Federal 9mm 115gr FMJ 50rd". Rounds and caliber are read from it.',
    )
    price = blocks.DecimalBlock(min_value=0, decimal_places=2, help_text="Price of the box or case.")
    rounds = blocks.IntegerBlock(
        required=False, min_value=1, help_text="Rounds in the box or case. Leave empty to read it from the title."
    )
    currency = blocks.CharBlock(
        required=False, default="$", max_length=5, help_text="Symbol or code shown before amounts ($, EUR ...)."
    )

    class Meta:
        icon = "tag"
        label = "Cost per round"
        template = "wagtail_gunsnprices/blocks/cost_per_round.html"

    def clean(self, value):
        value = super().clean(value)
        data = cost_per_round_data(value.get("price") or 0, value.get("rounds"), value.get("title") or "")
        if not data.rounds:
            raise StructBlockValidationError(
                block_errors={
                    "rounds": ValidationError(
                        'Enter the number of rounds, or put it in the title ("50rd", "Box of 20", "1000 Rounds").'
                    )
                }
            )
        return value

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        context["cpr"] = cost_per_round_data(
            value.get("price") or 0, value.get("rounds"), value.get("title") or "", value.get("currency") or "$"
        )
        return context


class FirearmSpecsBlock(blocks.StructBlock):
    """A product title -> spec table: brand, model, configuration, caliber, capacity, barrel length."""

    title = blocks.CharBlock(
        label="Product title",
        help_text='As a store writes it, e.g. "Glock 19 Gen 5 MOS 9mm 4.02in 15rd". Ammo titles work too.',
    )
    brand = blocks.CharBlock(required=False, help_text="Manufacturer, for titles that do not name it.")
    mpn = blocks.CharBlock(
        required=False, label="Part number", help_text="Manufacturer part number. Glock part numbers are decoded."
    )
    price = blocks.DecimalBlock(required=False, min_value=0, decimal_places=2, help_text="Optional price to show.")
    currency = blocks.CharBlock(required=False, default="$", max_length=5, help_text="Shown before the price.")
    link_prices = blocks.BooleanBlock(
        required=False,
        default=True,
        label="Link to prices",
        help_text="Link the caliber to its ammo price comparison page on gunsnprices.com.",
    )

    class Meta:
        icon = "list-ul"
        label = "Firearm specs"
        template = "wagtail_gunsnprices/blocks/firearm_specs.html"

    def _specs(self, value):
        return firearm_specs(
            value.get("title") or "",
            brand=value.get("brand") or None,
            mpn=value.get("mpn") or "",
            price=value.get("price"),
            currency=value.get("currency") or "$",
            link_calibers=bool(value.get("link_prices")),
        )

    def clean(self, value):
        value = super().clean(value)
        if not self._specs(value).recognized:
            raise StructBlockValidationError(
                block_errors={
                    "title": ValidationError(
                        "Nothing recognized in this title: no brand, model, caliber, capacity, barrel length or rounds."
                    )
                }
            )
        return value

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        context["specs"] = self._specs(value)
        return context
