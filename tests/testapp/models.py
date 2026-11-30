from wagtail.admin.panels import FieldPanel
from wagtail.fields import StreamField
from wagtail.models import Page

from wagtail_gunsnprices.blocks import CaliberChoiceBlock, CaliberTableBlock, CostPerRoundBlock, FirearmSpecsBlock
from wagtail_gunsnprices.fields import CaliberField


class GunPage(Page):
    favorite_caliber = CaliberField(blank=True)
    handgun_caliber = CaliberField(blank=True, types=["handgun"])
    body = StreamField(
        [
            ("caliber_table", CaliberTableBlock()),
            ("cost_per_round", CostPerRoundBlock()),
            ("firearm_specs", FirearmSpecsBlock()),
            ("caliber", CaliberChoiceBlock(types=["handgun", "rifle"])),
        ],
        blank=True,
    )

    content_panels = Page.content_panels + [
        FieldPanel("favorite_caliber"),
        FieldPanel("handgun_caliber"),
        FieldPanel("body"),
    ]

    template = "testapp/gun_page.html"
