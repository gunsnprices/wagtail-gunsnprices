# Hand-written so it works on every Wagtail version under test: the StreamField block list is left empty
# (it does not affect the database schema) and the dependency is the latest wagtailcore migration.
import django.db.models.deletion
import wagtail.fields
import wagtail_gunsnprices.fields
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("wagtailcore", "__latest__"),
    ]

    operations = [
        migrations.CreateModel(
            name="GunPage",
            fields=[
                (
                    "page_ptr",
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to="wagtailcore.page",
                    ),
                ),
                ("favorite_caliber", wagtail_gunsnprices.fields.CaliberField(blank=True, max_length=40)),
                ("handgun_caliber", wagtail_gunsnprices.fields.CaliberField(blank=True, max_length=40, types=["handgun"])),
                ("body", wagtail.fields.StreamField([], blank=True)),
            ],
            options={
                "abstract": False,
            },
            bases=("wagtailcore.page",),
        ),
    ]
