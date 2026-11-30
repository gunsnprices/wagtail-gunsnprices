from django.test import SimpleTestCase

from wagtail_gunsnprices.calibers import TYPE_LABELS, caliber_choices, calibers, get_caliber, type_label
from wagtail_gunsnprices.specs import (
    caliber_rows,
    cost_per_round_data,
    firearm_specs,
    format_count,
    format_money,
    format_per_round,
)


class CaliberHelpersTests(SimpleTestCase):
    def test_get_caliber_by_id_and_by_spelling(self):
        self.assertEqual(get_caliber("9x19mmparabellum").name, "9×19mm Parabellum")
        self.assertEqual(get_caliber("9mm Luger").id, "9x19mmparabellum")
        self.assertEqual(get_caliber(" 300 BLK ").name, ".300 AAC Blackout")
        self.assertIsNone(get_caliber("coffee"))
        self.assertIsNone(get_caliber(""))
        self.assertIsNone(get_caliber(None))

    def test_calibers_sorted_by_type_then_name(self):
        items = calibers()
        self.assertEqual(len(items), 293)
        ranks = [list(TYPE_LABELS).index(c.type) for c in items]
        self.assertEqual(ranks, sorted(ranks))
        handguns = [c for c in items if c.type == "handgun"]
        self.assertEqual([c.name.lower() for c in handguns], sorted(c.name.lower() for c in handguns))

    def test_calibers_filtered_by_type(self):
        self.assertEqual({c.type for c in calibers("shotgun")}, {"shotgun"})
        self.assertEqual({c.type for c in calibers(["handgun", "rimfire"])}, {"handgun", "rimfire"})
        with self.assertRaises(ValueError):
            calibers(["laser"])

    def test_choices_flat_and_grouped(self):
        flat = caliber_choices()
        self.assertIn(("9x19mmparabellum", "9×19mm Parabellum"), flat)
        self.assertEqual(len(flat), 293)
        grouped = caliber_choices(grouped=True)
        self.assertEqual([g[0] for g in grouped], list(TYPE_LABELS.values()))
        self.assertEqual(sum(len(g[1]) for g in grouped), 293)
        self.assertEqual([g[0] for g in caliber_choices(types="rifle", grouped=True)], ["Rifle"])

    def test_type_label(self):
        self.assertEqual(type_label("handgun"), "Handgun")
        self.assertEqual(type_label("other"), "Other")


class SpecHelpersTests(SimpleTestCase):
    def test_formatting(self):
        self.assertEqual(format_money(1234.5), "$1,234.50")
        self.assertEqual(format_money("18.99", "EUR"), "EUR 18.99")
        self.assertEqual(format_money(5, "€"), "€5.00")
        self.assertEqual(format_per_round(0.3798), "$0.38")
        self.assertEqual(format_per_round(0.0659), "$0.066")
        self.assertEqual(format_count(1000), "1,000")

    def test_caliber_rows_keep_order_and_skip_unknown(self):
        rows = caliber_rows(["308win", "9mm Luger", "nope", "308win"])
        self.assertEqual([r.name for r in rows], [".308 Win", "9×19mm Parabellum"])
        self.assertEqual(rows[0].type_label, "Rifle")
        self.assertTrue(rows[0].url.startswith("https://gunsnprices.com/ammo/"))

    def test_cost_per_round_from_title(self):
        data = cost_per_round_data("18.99", title="Federal 9mm 115gr FMJ 50rd")
        self.assertEqual(data.rounds, 50)
        self.assertAlmostEqual(data.cost_per_round, 0.3798)
        self.assertEqual(data.caliber.id, "9x19mmparabellum")
        self.assertEqual(data.cost_per_round_display, "$0.38")
        self.assertEqual(data.rounds_display, "50")
        self.assertEqual(data.price_display, "$18.99")

    def test_cost_per_round_explicit_rounds_win(self):
        data = cost_per_round_data(449.99, rounds=1000, title="PMC 5.56 55gr 20rd", currency="USD")
        self.assertEqual(data.rounds, 1000)
        self.assertEqual(data.cost_per_round_display, "USD 0.45")

    def test_cost_per_round_without_rounds(self):
        data = cost_per_round_data(10, title="Mystery box")
        self.assertIsNone(data.rounds)
        self.assertIsNone(data.cost_per_round)
        self.assertEqual(data.cost_per_round_display, "")

    def test_firearm_specs_rows(self):
        specs = firearm_specs("Glock 19 Gen 5 MOS 9mm 4.02in 15rd Pistol", price="549.99")
        rows = {r.key: r for r in specs.rows}
        self.assertEqual(rows["kind"].value, "Firearm")
        self.assertEqual(rows["brand"].value, "Glock")
        self.assertEqual(rows["model"].value, "Glock 19 Gen 5 MOS")
        self.assertEqual(rows["configs"].value, "MOS")
        self.assertEqual(rows["caliber"].value, "9×19mm Parabellum")
        self.assertTrue(rows["caliber"].url)
        self.assertEqual(rows["capacity"].value, "15 rounds")
        self.assertEqual(rows["barrel"].value, '4.02"')
        self.assertEqual(rows["price"].value, "$549.99")
        self.assertTrue(specs.recognized)

    def test_firearm_specs_no_links_and_mpn(self):
        specs = firearm_specs("GLOCK 9MM PISTOL 15RD", brand="Glock", mpn="UA4350201", link_calibers=False)
        rows = {r.key: r for r in specs.rows}
        self.assertEqual(rows["model"].value, "Glock 43")
        self.assertEqual(rows["caliber"].url, "")

    def test_firearm_specs_ammo(self):
        specs = firearm_specs("Winchester 308 150gr PowerMax Bonded 20rds", price=31.99)
        rows = {r.key: r for r in specs.rows}
        self.assertEqual(rows["kind"].value, "Ammo")
        self.assertEqual(rows["rounds"].value, "20")
        self.assertEqual(rows["cpr"].value, "$1.60")

    def test_firearm_specs_unrecognized(self):
        self.assertFalse(firearm_specs("Coffee mug").recognized)
        self.assertFalse(firearm_specs("Coffee mug", price=5).recognized)
