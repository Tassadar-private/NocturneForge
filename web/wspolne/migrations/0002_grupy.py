from django.db import migrations

GRUPY = ["rodzina", "znajomi"]


def utworz(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for nazwa in GRUPY:
        Group.objects.get_or_create(name=nazwa)


class Migration(migrations.Migration):
    dependencies = [
        ("wspolne", "0001_osoby"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    # Cofnięcie nie usuwa grup, bo mogą już mieć członków.
    operations = [migrations.RunPython(utworz, migrations.RunPython.noop)]
