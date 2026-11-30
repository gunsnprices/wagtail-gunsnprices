# Changelog

## 0.1.0 (2026-11-30)

First release.

- `CaliberTableBlock`: pick calibers, get a table with the caliber type and a link to its GunsNPrices ammo price
  comparison page.
- `CostPerRoundBlock`: box price plus rounds, or an ammo title the rounds are read from, rendered as a cost per
  round table.
- `FirearmSpecsBlock`: a product title rendered as a spec table (brand, model, configuration, features, caliber,
  capacity, barrel length; rounds per box and cost per round for ammo).
- `CaliberChoiceBlock` / `CaliberMultipleChoiceBlock`: choice blocks over the 293 calibers, grouped by type and
  optionally limited to some types. Their choices are not frozen into migrations.
- `CaliberField` model field and `CaliberChoiceField` form field, with `get_<name>_caliber()` on the model.
- Plain helpers in `wagtail_gunsnprices.calibers` and `wagtail_gunsnprices.specs` for your own views and templates.
- Tested on Wagtail 6.4, 7.4 and 8.1 with Django 4.2 to 6.1, Python 3.9 to 3.13.
