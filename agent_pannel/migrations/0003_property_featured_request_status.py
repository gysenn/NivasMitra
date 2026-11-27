from django.db import migrations, models


def mark_existing_featured_properties(apps, schema_editor):
    Property = apps.get_model("agent_pannel", "Property")
    Property.objects.filter(is_featured=True).update(featured_request_status="approved")


class Migration(migrations.Migration):

    dependencies = [
        ("agent_pannel", "0002_alter_property_id_alter_propertyimage_id"),
    ]

    operations = [
        migrations.AddField(
            model_name="property",
            name="featured_request_status",
            field=models.CharField(
                choices=[
                    ("none", "No Request"),
                    ("pending", "Pending Review"),
                    ("approved", "Approved"),
                    ("rejected", "Rejected"),
                ],
                default="none",
                max_length=20,
            ),
        ),
        migrations.RunPython(mark_existing_featured_properties, migrations.RunPython.noop),
    ]
