from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from wagtail.blocks import StructBlockValidationError

from wagtail_gunsnprices.blocks import (
    CaliberChoiceBlock,
    CaliberMultipleChoiceBlock,
    CaliberTableBlock,
    CostPerRoundBlock,
    FirearmSpecsBlock,
)


def flat_choices(block):
    out = []
    for key, value in block.field.choices:
        if isinstance(value, (list, tuple)):
            out.extend(k for k, _ in value)
        else:
            out.append(key)
    return out


class CaliberChoiceBlockTests(SimpleTestCase):
    def test_choices_grouped_and_filtered(self):
        block = CaliberChoiceBlock(types=["shotgun"])
        groups = [label for label, options in block.field.choices if isinstance(options, (list, tuple))]
        self.assertEqual(groups, ["Shotgun"])
        self.assertIn("12gauge", flat_choices(block))
        self.assertNotIn("9x19mmparabellum", flat_choices(block))
        self.assertEqual(len([c for c in flat_choices(CaliberChoiceBlock()) if c]), 293)

    def test_clean_and_render(self):
        block = CaliberChoiceBlock()
        self.assertEqual(block.clean("308win"), "308win")
        with self.assertRaises(ValidationError):
            block.clean("coffee")
        self.assertEqual(block.get_prep_value(block.to_python("308win")), "308win")

    def test_deconstruct_does_not_freeze_choices(self):
        path, args, kwargs = CaliberChoiceBlock(types=["handgun"], required=False).deconstruct()
        self.assertEqual(path, "wagtail_gunsnprices.blocks.CaliberChoiceBlock")
        self.assertEqual(kwargs, {"types": ["handgun"], "required": False})
        path, args, kwargs = CaliberMultipleChoiceBlock(help_text="x").deconstruct()
        self.assertEqual(path, "wagtail_gunsnprices.blocks.CaliberMultipleChoiceBlock")
        self.assertEqual(kwargs, {"help_text": "x"})

    def test_multiple_choice_values(self):
        block = CaliberMultipleChoiceBlock()
        self.assertEqual(block.clean(["308win", "9x19mmparabellum"]), ["308win", "9x19mmparabellum"])
        with self.assertRaises(ValidationError):
            block.clean([])
        with self.assertRaises(ValidationError):
            block.clean(["nope"])


class CaliberTableBlockTests(SimpleTestCase):
    def test_render(self):
        block = CaliberTableBlock()
        value = block.to_python(
            {"heading": "Handgun calibers", "calibers": ["9x19mmparabellum", "45acp"], "show_type": True, "link_prices": True}
        )
        html = block.render(value)
        self.assertIn("<h3", html)
        self.assertIn("Handgun calibers", html)
        self.assertIn("9×19mm Parabellum", html)
        self.assertIn(".45 ACP", html)
        self.assertIn("<th scope=\"col\">Type</th>", html)
        self.assertIn("Handgun", html)
        self.assertIn('href="https://gunsnprices.com/ammo/handgun-ammo/9-19mm-parabellum"', html)
        self.assertEqual(html.count("Compare prices"), 2)

    def test_render_without_type_and_links(self):
        block = CaliberTableBlock()
        value = block.to_python({"calibers": ["308win"], "show_type": False, "link_prices": False})
        html = block.render(value)
        self.assertIn(".308 Win", html)
        self.assertNotIn("Type", html)
        self.assertNotIn("href", html)
        self.assertNotIn("<h3", html)

    def test_clean_needs_a_caliber(self):
        block = CaliberTableBlock()
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python({"calibers": []}))
        cleaned = block.clean(block.to_python({"calibers": ["308win"], "show_type": True, "link_prices": True}))
        self.assertEqual(cleaned["calibers"], ["308win"])

    def test_prep_value_roundtrip(self):
        block = CaliberTableBlock()
        raw = {"heading": "", "calibers": ["308win"], "show_type": True, "link_prices": False}
        self.assertEqual(block.get_prep_value(block.to_python(raw)), raw)


class CostPerRoundBlockTests(SimpleTestCase):
    def test_rounds_from_title(self):
        block = CostPerRoundBlock()
        value = block.to_python({"title": "Federal 9mm 115gr FMJ 50rd", "price": "18.99", "rounds": None, "currency": "$"})
        cleaned = block.clean(value)
        self.assertEqual(cleaned["price"], Decimal("18.99"))
        html = block.render(cleaned)
        self.assertIn("$18.99", html)
        self.assertIn("<td>50</td>", html)
        self.assertIn("<strong>$0.38</strong>", html)
        self.assertIn('href="https://gunsnprices.com/ammo/handgun-ammo/9-19mm-parabellum"', html)

    def test_explicit_rounds_and_currency(self):
        block = CostPerRoundBlock()
        value = block.to_python({"title": "", "price": "289.99", "rounds": 1000, "currency": "EUR"})
        html = block.render(block.clean(value))
        self.assertIn("EUR 289.99", html)
        self.assertIn("<td>1,000</td>", html)
        self.assertIn("<strong>EUR 0.29</strong>", html)
        self.assertNotIn("Caliber", html)

    def test_missing_rounds_is_an_error_on_the_rounds_field(self):
        block = CostPerRoundBlock()
        value = block.to_python({"title": "Mystery ammo", "price": "10.00", "rounds": None, "currency": "$"})
        with self.assertRaises(StructBlockValidationError) as cm:
            block.clean(value)
        self.assertIn("rounds", cm.exception.block_errors)

    def test_price_is_required(self):
        block = CostPerRoundBlock()
        with self.assertRaises(StructBlockValidationError) as cm:
            block.clean(block.to_python({"title": "Federal 9mm 50rd", "price": None, "rounds": None}))
        self.assertIn("price", cm.exception.block_errors)


class FirearmSpecsBlockTests(SimpleTestCase):
    def test_render_firearm(self):
        block = FirearmSpecsBlock()
        value = block.to_python(
            {"title": "Glock 19 Gen 5 MOS 9mm 4.02in 15rd Pistol", "brand": "", "mpn": "", "price": "549.99", "currency": "$", "link_prices": True}
        )
        html = block.render(block.clean(value))
        self.assertIn("<caption", html)
        self.assertIn("Glock 19 Gen 5 MOS", html)
        self.assertIn("<th scope=\"row\">Model</th>", html)
        self.assertIn("15 rounds", html)
        self.assertIn("<td>4.02&quot;</td>", html)
        self.assertIn("$549.99", html)
        self.assertIn('href="https://gunsnprices.com/ammo/handgun-ammo/9-19mm-parabellum"', html)
        self.assertIn("gnp-firearm-specs__row--caliber", html)

    def test_render_without_links(self):
        block = FirearmSpecsBlock()
        value = block.to_python({"title": "Ruger 10/22 Carbine 22LR 18.5in 10rd", "link_prices": False})
        html = block.render(value)
        self.assertIn(".22 LR", html)
        self.assertNotIn("href", html)

    def test_mpn_and_brand_help(self):
        block = FirearmSpecsBlock()
        value = block.to_python({"title": "GLOCK 9MM PISTOL 15RD", "brand": "Glock", "mpn": "UA4350201"})
        self.assertIn("Glock 43", block.render(value))

    def test_unrecognized_title_is_an_error(self):
        block = FirearmSpecsBlock()
        with self.assertRaises(StructBlockValidationError) as cm:
            block.clean(block.to_python({"title": "Coffee mug", "link_prices": True}))
        self.assertIn("title", cm.exception.block_errors)
