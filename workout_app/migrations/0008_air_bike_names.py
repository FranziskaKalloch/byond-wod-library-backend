import re
from django.db import migrations


AIR_BIKE = 'Air Bike (Echo / Assault Bike)'
ALIASES = {'Fan Bike', 'Fan BIke', 'Air Bike', 'Echo Bike', 'Assault Bike'}


def normalize_air_bikes(apps, schema_editor):
    Workout = apps.get_model('workout_app', 'Workout')
    alias = schema_editor.connection.alias
    text_fields = ('name', 'description', 'workout_description', 'scaling', 'notes', 'load')
    for workout in Workout.objects.using(alias).all().iterator():
        changes = {}
        for field in ('equipment', 'movements'):
            old = getattr(workout, field)
            new = list(dict.fromkeys(AIR_BIKE if value in ALIASES else value for value in old))
            if old != new:
                changes[field] = new
        for field in text_fields:
            old = getattr(workout, field)
            new = re.sub(r'\bFan Bike\b', AIR_BIKE, old, flags=re.IGNORECASE)
            limit = Workout._meta.get_field(field).max_length
            if limit and len(new) > limit:
                new = re.sub(r'\bFan Bike\b', 'Air Bike', old, flags=re.IGNORECASE)
            if old != new:
                changes[field] = new
        if changes:
            # Keep edit timestamps and athletes' private historical log snapshots intact.
            Workout.objects.using(alias).filter(pk=workout.pk).update(**changes)


class Migration(migrations.Migration):
    dependencies = [('workout_app', '0007_workout_weekly_number_alter_workout_collection_and_more')]
    operations = [migrations.RunPython(normalize_air_bikes, migrations.RunPython.noop)]
