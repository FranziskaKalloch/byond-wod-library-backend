from django.db import migrations


def normalize_equipment(apps, schema_editor):
    Workout = apps.get_model('workout_app', 'Workout')
    alias = schema_editor.connection.alias
    names = {'Carry-Gewichte (Art offen)': 'Odd Objects', 'Carry weights': 'Odd Objects', 'Carry weights (unspecified)': 'Odd Objects', 'Carry Weights': 'Odd Objects', 'Air Runner': 'Assault Runner', 'Skie Erg': 'Ski Erg', 'SkieErg': 'Ski Erg', 'Dip Barren': 'Dip Bars'}
    for workout in Workout.objects.using(alias).only('pk', 'equipment').iterator():
        equipment = list(dict.fromkeys(names.get(value, value) for value in workout.equipment))
        if equipment != workout.equipment:
            Workout.objects.using(alias).filter(pk=workout.pk).update(equipment=equipment)


class Migration(migrations.Migration):
    dependencies = [('workout_app', '0003_remove_workout_entry_type_workout_rounds_and_more')]
    operations = [migrations.RunPython(normalize_equipment, migrations.RunPython.noop)]
