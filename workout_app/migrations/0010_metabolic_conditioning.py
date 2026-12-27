from django.db import migrations


def add_category(apps, schema_editor):
    apps.get_model('workout_app', 'Category').objects.using(schema_editor.connection.alias).get_or_create(name='Metabolic Conditioning')


class Migration(migrations.Migration):
    dependencies = [('workout_app', '0009_workout_format_config')]
    operations = [migrations.RunPython(add_category, migrations.RunPython.noop)]
