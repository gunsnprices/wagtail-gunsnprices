"""A model field and a form field for a caliber, stored by its GunsNPrices id."""
from __future__ import annotations

from django import forms
from django.db import models

from .calibers import Types, caliber_choices, get_caliber

__all__ = ["CaliberField", "CaliberChoiceField"]


class CaliberChoiceField(forms.ChoiceField):
    """Form field with the 293 calibers grouped by type. ``types=["handgun"]`` limits the list."""

    def __init__(self, types: Types = None, **kwargs):
        kwargs.setdefault("choices", caliber_choices(types=types, grouped=True))
        super().__init__(**kwargs)


class CaliberField(models.CharField):
    """``CharField`` holding a caliber id such as ``"9x19mmparabellum"``.

    The choices are the GunsNPrices caliber list grouped by type, so the admin shows a select and Django gives you
    ``get_<name>_display()`` for the name. The field also adds ``get_<name>_caliber()`` returning the
    :class:`gunsnprices.Caliber` (name, type, price page url). The choices are not written into migrations.
    """

    description = "Caliber (GunsNPrices id)"

    def __init__(self, *args, types: Types = None, **kwargs):
        self.caliber_types = (types,) if isinstance(types, str) else (tuple(types) if types else None)
        kwargs.setdefault("max_length", 40)
        kwargs["choices"] = caliber_choices(types=self.caliber_types, grouped=True)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs.pop("choices", None)
        if self.caliber_types:
            kwargs["types"] = list(self.caliber_types)
        return name, path, args, kwargs

    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)

        def _get_caliber(instance, _attname=self.attname):
            return get_caliber(getattr(instance, _attname))

        _get_caliber.__name__ = "get_%s_caliber" % name
        _get_caliber.__doc__ = "The gunsnprices.Caliber for this %s, or None." % name
        setattr(cls, _get_caliber.__name__, _get_caliber)
