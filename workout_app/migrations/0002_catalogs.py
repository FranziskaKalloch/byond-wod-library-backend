from django.db import migrations

CATEGORIES = ['Endurance','Conditioning','Mixed Modal','Movement Conditioning','Gymnastic Bias','Barbell Bias','Strength','Strength Endurance','Weightlifting','Functional Bodybuilding','Metcon','Odd Object']
GYM = ['Toes-to-Bar','Bar Muscle-up','Ring Muscle-up','Handstand Push-ups','Handstand Walk','Wall Walk','Rope Climb','Pull-up','Dip','Rings']
BARBELL = ['Snatch','Clean','Jerk','Front Squat','Back Squat','Overhead Squat','Deadlift','Thruster','Strict Press','Push Press']

def seed(apps, schema_editor):
    Category = apps.get_model('workout_app','Category')
    Movement = apps.get_model('workout_app','Movement')
    alias = schema_editor.connection.alias
    for name in CATEGORIES:
        Category.objects.using(alias).get_or_create(name=name)
    for discipline, names in [('gymnastics',GYM),('barbell',BARBELL)]:
        for name in names:
            Movement.objects.using(alias).get_or_create(name=name, discipline=discipline)

class Migration(migrations.Migration):
    dependencies = [('workout_app','0001_initial')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
