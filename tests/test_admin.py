"""End to end: the blocks in the Wagtail admin page editor and on the published page."""
from wagtail.models import Page, Site
from wagtail.test.utils import WagtailPageTestCase
from wagtail.test.utils.form_data import nested_form_data, streamfield

from tests.testapp.models import GunPage


class AdminTests(WagtailPageTestCase):
    def setUp(self):
        # the default site serves the "Welcome" page that Wagtail's migrations create; add pages under it
        self.root = Site.objects.get(is_default_site=True).root_page
        self.user = self.login()

    def test_can_create_page_with_all_blocks(self):
        self.assertCanCreateAt(Page, GunPage)
        data = nested_form_data(
            {
                "title": "Range day",
                "slug": "range-day",
                "favorite_caliber": "9x19mmparabellum",
                "handgun_caliber": "45acp",
                "body": streamfield(
                    [
                        ("cost_per_round", {"title": "Federal 9mm 115gr FMJ 50rd", "price": "18.99", "rounds": "", "currency": "$"}),
                        (
                            "firearm_specs",
                            {"title": "Glock 19 Gen 5 MOS 9mm 4.02in 15rd", "brand": "", "mpn": "", "price": "", "currency": "$", "link_prices": "on"},
                        ),
                        ("caliber", "308win"),
                        ("caliber_table", {"heading": "What we shot", "show_type": "on", "link_prices": "on"}),
                    ]
                ),
            }
        )
        # a multiple select posts one key with several values; nested_form_data would index them
        data["body-3-value-calibers"] = ["9x19mmparabellum", "308win"]
        self.assertCanCreate(self.root, GunPage, data)

        page = GunPage.objects.get(slug="range-day")
        self.assertEqual(page.favorite_caliber, "9x19mmparabellum")
        self.assertEqual([b.block_type for b in page.body], ["cost_per_round", "firearm_specs", "caliber", "caliber_table"])
        self.assertEqual(page.body[3].value["calibers"], ["9x19mmparabellum", "308win"])

        response = self.client.get(page.url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("<strong>$0.38</strong>", html)
        self.assertIn("Glock 19 Gen 5 MOS", html)
        self.assertIn('<p class="caliber-choice">308win</p>', html)
        self.assertIn("What we shot", html)
        self.assertIn(".308 Win", html)
        self.assertIn('<p class="favorite">9×19mm Parabellum</p>', html)

    def test_block_errors_are_shown_in_the_editor(self):
        data = nested_form_data(
            {
                "title": "Broken",
                "slug": "broken",
                "favorite_caliber": "",
                "handgun_caliber": "",
                "body": streamfield(
                    [
                        ("cost_per_round", {"title": "Mystery ammo", "price": "10.00", "rounds": "", "currency": "$"}),
                        ("firearm_specs", {"title": "Coffee mug", "brand": "", "mpn": "", "price": "", "currency": "$"}),
                    ]
                ),
            }
        )
        response = self.client.post(
            f"/admin/pages/add/testapp/gunpage/{self.root.pk}/", {**data, "action-publish": "action-publish"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(GunPage.objects.filter(slug="broken").exists())
        html = response.content.decode()
        self.assertIn("Enter the number of rounds", html)
        self.assertIn("Nothing recognized in this title", html)

    def test_edit_view_renders_block_forms(self):
        page = self.root.add_child(instance=GunPage(title="Edit me", slug="edit-me"))
        response = self.client.get(f"/admin/pages/{page.pk}/edit/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for label in ("Caliber table", "Cost per round", "Firearm specs"):
            self.assertIn(label, html)
        self.assertIn("9×19mm Parabellum", html)
