from django import forms
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from wagtail.models import Page

from tests.testapp.models import GunPage
from wagtail_gunsnprices.fields import CaliberChoiceField, CaliberField


class CaliberFieldTests(TestCase):
    def test_choices_and_display(self):
        field = GunPage._meta.get_field("favorite_caliber")
        self.assertIsInstance(field, CaliberField)
        self.assertEqual(field.max_length, 40)
        self.assertEqual(sum(len(options) for _, options in field.choices), 293)
        page = GunPage(title="Test", favorite_caliber="9x19mmparabellum")
        self.assertEqual(page.get_favorite_caliber_display(), "9×19mm Parabellum")
        self.assertEqual(page.get_favorite_caliber_caliber().type, "handgun")
        self.assertIsNone(GunPage(title="Test").get_favorite_caliber_caliber())

    def test_types_limit_the_choices(self):
        field = GunPage._meta.get_field("handgun_caliber")
        self.assertEqual([label for label, _ in field.choices], ["Handgun"])

    def test_validation(self):
        root = Page.objects.get(depth=1)
        page = root.add_child(instance=GunPage(title="Valid", slug="valid", favorite_caliber="308win"))
        page.full_clean()
        bad = GunPage(title="Bad", slug="bad", favorite_caliber="coffee", path="00010002", depth=2)
        with self.assertRaises(ValidationError) as cm:
            bad.full_clean()
        self.assertIn("favorite_caliber", cm.exception.error_dict)

    def test_deconstruct_has_no_choices(self):
        name, path, args, kwargs = GunPage._meta.get_field("handgun_caliber").deconstruct()
        self.assertEqual(path, "wagtail_gunsnprices.fields.CaliberField")
        self.assertNotIn("choices", kwargs)
        self.assertEqual(kwargs["types"], ["handgun"])
        self.assertTrue(kwargs["blank"])
        name, path, args, kwargs = GunPage._meta.get_field("favorite_caliber").deconstruct()
        self.assertNotIn("types", kwargs)
        rebuilt = CaliberField(*args, **kwargs)
        self.assertEqual(sum(len(o) for _, o in rebuilt.choices), 293)

    def test_model_form_field(self):
        form_field = GunPage._meta.get_field("handgun_caliber").formfield()
        self.assertTrue(form_field.valid_value("45acp"))
        self.assertFalse(form_field.valid_value("308win"))


class CaliberChoiceFieldTests(SimpleTestCase):
    def test_form_field(self):
        class F(forms.Form):
            caliber = CaliberChoiceField(types="rifle")
            any_caliber = CaliberChoiceField(required=False)

        form = F({"caliber": "308win", "any_caliber": ""})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(F({"caliber": "45acp"}).is_valid())
        self.assertIn('<optgroup label="Rifle">', str(form["caliber"]))
