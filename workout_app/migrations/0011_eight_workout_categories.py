from django.db import migrations


# Frozen catalogue: this migration must not depend on future application constants.
CATEGORIES = ['Skill', 'Strength', 'Power', 'Power Endurance', 'Muscular Endurance',
              'Metabolic Conditioning', 'Endurance', 'Functional Bodybuilding']
MAPPING = {'Workout': 'Metabolic Conditioning', 'Conditioning': 'Metabolic Conditioning',
           'Muscle Endurance': 'Muscular Endurance', 'Strength Endurance': 'Muscular Endurance',
           'Mixed Modal': 'Metabolic Conditioning', 'Strength under Fatigue': 'Strength'}
FOCUS = {'Mixed Modal': 'Mixed Modal', 'Strength under Fatigue': 'Strength under Fatigue'}
TAG_ALIASES = {'Muscle Endurance': 'Muscular Endurance', 'Strength Endurance': 'Muscular Endurance',
               'Kraftausdauer': 'Muscular Endurance', 'Mixed Modal Muscle Endurance': 'Mixed Modal Muscular Endurance',
               'MetCon': 'Metabolic Conditioning', 'Metcon': 'Metabolic Conditioning',
               'Metcon Workout': 'Metabolic Conditioning', 'Conditioning': 'Metabolic Conditioning'}


def consolidate_categories(apps, schema_editor):
    alias = schema_editor.connection.alias
    Category = apps.get_model('workout_app', 'Category')
    Workout = apps.get_model('workout_app', 'Workout')
    categories = {name: Category.objects.using(alias).get_or_create(name=name)[0] for name in CATEGORIES}
    for workout in Workout.objects.using(alias).select_related('category').iterator():
        original = workout.category.name
        updates = {}
        if original in MAPPING:
            updates['category_id'] = categories[MAPPING[original]].pk
        tags = list(dict.fromkeys(TAG_ALIASES.get(tag, tag) for tag in workout.tags))
        if original in FOCUS and FOCUS[original] not in tags:
            tags.append(FOCUS[original])
        if tags != workout.tags:
            updates['tags'] = tags
        if updates:
            # QuerySet.update preserves creation/update times and all related data.
            Workout.objects.using(alias).filter(pk=workout.pk).update(**updates)
    Category.objects.using(alias).filter(name__in=MAPPING).delete()


class Migration(migrations.Migration):
    dependencies = [('workout_app', '0010_metabolic_conditioning')]
    operations = [migrations.RunPython(consolidate_categories, migrations.RunPython.noop)]
