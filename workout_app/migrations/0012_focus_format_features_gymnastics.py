import hashlib
import json
from django.db import migrations, models

FOCUS_OPTIONS = ['Grip Bias', 'Bodyweight', 'Gymnastics', 'Weightlifting', 'Barbell Cycling', 'For Max Load', 'Strength', 'Skill', 'Carries', 'Midline', 'Engine', 'Accessory']
FOCUS_ALIASES = {'Dumbbell': None, 'Dumbbells': None, 'DB': None, 'Longer Workouts': None, 'Shoulder Bias': None, 'Overhead Work': None, 'Lunges': None, 'Lunge': None, 'Squat': None, 'Hinge': None, 'Muscular Endurance': None, 'Muscle Endurance': None, 'Strength Endurance': None, 'Kraftausdauer': None, 'Functional Bodybuilding': None, 'Mixed Modal Muscular Endurance': None, 'Mixed Modal Muscle Endurance': None, 'Mixed Modal Muscle Endurace': None, 'Power': None, 'Power Endurance': None, 'Mixed Modal': None, 'High Rep Workout': None, 'Jump Rope': None, 'Jump Ropes': None, 'Seilspringen': None, 'Chipper': None, 'Unterbrechungen': None, 'Intervals': None, 'Interruptions': None, 'Interruption': None, 'Intervalle': None, 'interuptions': None, 'Gymnastic': 'Gymnastics', 'Handstand': 'Gymnastics', 'Handstand Walk': 'Gymnastics', 'Handstand Hold': 'Gymnastics', 'Handstand Push-ups': 'Gymnastics', 'Strict Handstand Push-ups': 'Gymnastics', 'Grip': 'Grip Bias', 'Strength under Fatigue': 'Strength', 'Kraft unter Vorermüdung': 'Strength', 'Strength under Fatigue*': 'Strength', 'Strength Conditioning': 'Strength', 'Strength Conditioning*': 'Strength', 'Absolute Strength': 'Strength', 'Maximalkraft': 'Strength', 'MetCon': 'Engine', 'Metcon': 'Engine', 'Metcon Workout': 'Engine', 'Metabolic Conditioning': 'Engine', 'Conditioning': 'Engine', 'Endurance': 'Engine', 'Sprints': 'Engine', 'Erg': 'Engine', 'Carrys': 'Carries', 'Carry': 'Carries', 'Tragen': 'Carries', 'Accessory Bias': 'Accessory', 'Schulter': None, 'Überkopf': None}
FORMAT_FEATURE_ALIASES = {'Intervals': 'Intervals', 'Intervalle': 'Intervals', 'Interruptions': 'Interruptions', 'Interruption': 'Interruptions', 'interuptions': 'Interruptions', 'Unterbrechungen': 'Interruptions'}


def preserved_data(apps, alias):
    """Check every user's records internally without logging any private content."""
    Workout = apps.get_model('workout_app', 'Workout')
    specifications = [
        (Workout, [field.attname for field in Workout._meta.fields if field.name not in ('tags', 'format_features')]),
        (apps.get_model('workout_app', 'WorkoutLog'), None),
        (apps.get_model('workout_app', 'Favorite'), None),
        (Workout.gym_topics.through, None),
        (Workout.barbell_topics.through, None),
    ]
    fingerprints = []
    for model, fields in specifications:
        rows = model.objects.using(alias).order_by('pk')
        rows = rows.values(*fields) if fields else rows.values()
        digest, count = hashlib.sha256(), 0
        for row in rows.iterator():
            digest.update(json.dumps(row, sort_keys=True, default=str, ensure_ascii=False).encode('utf-8'))
            digest.update(b'\n')
            count += 1
        fingerprints.append((model._meta.db_table, count, digest.hexdigest()))
    return fingerprints


def update_catalogue(apps, schema_editor):
    alias = schema_editor.connection.alias
    Movement = apps.get_model('workout_app', 'Movement')
    Workout = apps.get_model('workout_app', 'Workout')
    before = preserved_data(apps, alias)
    for name in ['Ring Muscle-up', 'Strict Handstand Push-ups', 'Handstand Hold']:
        Movement.objects.using(alias).get_or_create(name=name, discipline='gymnastics')
    for workout in Workout.objects.using(alias).iterator():
        tags, features = [], list(workout.format_features)
        for value in workout.tags:
            if value in FORMAT_FEATURE_ALIASES:
                feature = FORMAT_FEATURE_ALIASES[value]
                if feature not in features:
                    features.append(feature)
                continue
            label = value if value in FOCUS_OPTIONS else FOCUS_ALIASES.get(value)
            if label and label not in tags:
                tags.append(label)
        if tags != workout.tags or features != workout.format_features:
            Workout.objects.using(alias).filter(pk=workout.pk).update(tags=tags, format_features=features)
    if preserved_data(apps, alias) != before:
        raise RuntimeError('Focus migration preservation check failed; transaction rolled back. Private pre-migration backup retained.')


class Migration(migrations.Migration):
    dependencies = [('workout_app', '0011_eight_workout_categories')]
    operations = [
        migrations.AddField(model_name='workout', name='format_features', field=models.JSONField(default=list, blank=True)),
        migrations.AlterField(model_name='workout', name='format', field=models.CharField(max_length=40, choices=[('Sets and Reps', 'Sets and Reps'), ('For Time', 'For Time'), ('Rounds For Time', 'Rounds For Time'), ('Chipper', 'Chipper'), ('EMOM', 'EMOM'), ('Ladder', 'Ladder'), ('AMRAP', 'AMRAP'), ('Tabata', 'Tabata'), ('Max Unbroken Reps', 'Max Unbroken Reps'), ('Intervals', 'Intervals'), ('Continuous', 'Continuous'), ('Other', 'Other'), ('Sets / Reps', 'Sets / Reps')])),
        migrations.RunPython(update_catalogue, migrations.RunPython.noop),
    ]
