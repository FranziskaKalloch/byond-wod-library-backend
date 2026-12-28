import math
import re
import unicodedata
from django.db import models
from rest_framework import serializers
from workout_app.models import Workout, Category, Movement
from workout_app.constants import TRAINING_TYPES, ENTRY_TYPES, LEGACY_FORMATS, EQUIPMENT_ALIASES, LEGACY_CATEGORIES, FOCUS_ALIASES, CATEGORIES, EQUIPMENT_GROUPS, RETIRED_CATEGORIES, CATEGORY_FOCUS, FORMAT_FEATURES, GYM_TOPIC_ALIASES

from workout_app.focus import normalize_focus
from workout_app.constants import normalize_equipment

class StrictCharField(serializers.CharField):
    def to_internal_value(self, value):
        if not isinstance(value, str):
            self.fail('invalid')
        return super().to_internal_value(value)

class RoundsField(serializers.IntegerField):
    def to_internal_value(self, value):
        if isinstance(value, bool) or not isinstance(value, int):
            self.fail('invalid')
        return super().to_internal_value(value)

class MinutesField(serializers.FloatField):
    def to_internal_value(self, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            self.fail('invalid')
        return super().to_internal_value(value)

class OptionalDateField(serializers.DateField):
    def to_internal_value(self, value):
        return None if value == '' else super().to_internal_value(value)

def text_list():
    return serializers.ListField(child=StrictCharField(max_length=500), max_length=100, required=False)

def type_list(source):
    return serializers.ListField(child=serializers.ChoiceField(choices=TRAINING_TYPES), max_length=4, source=source, required=False)

def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.casefold().strip()) if not unicodedata.combining(c))

class WorkoutSerializer(serializers.ModelSerializer):
    serializer_field_mapping = {
        **serializers.ModelSerializer.serializer_field_mapping,
        models.CharField: StrictCharField,
        models.TextField: StrictCharField,
    }
    entryType = serializers.SerializerMethodField()

    def get_entryType(self, instance):
        return {'Skill':'exercise','Strength':'exercise'}.get(instance.category.name,'workout')
    category = serializers.SlugRelatedField(slug_field='name', queryset=Category.objects.filter(name__in=CATEGORIES))
    formatConfig = serializers.JSONField(source='format_config', required=False)
    formatFeatures = serializers.ListField(child=serializers.ChoiceField(choices=FORMAT_FEATURES), source='format_features', max_length=2, required=False)
    rounds = RoundsField(min_value=1, max_value=1000, allow_null=True, required=False)
    duration = MinutesField(min_value=1, max_value=999, allow_null=True, required=False)
    durationMax = MinutesField(source="duration_max", min_value=1, max_value=999, allow_null=True, required=False)
    cap = MinutesField(min_value=1, max_value=999, allow_null=True, required=False)
    workoutDescription = StrictCharField(source='workout_description', max_length=5000, allow_blank=True, required=False)
    movements = text_list()
    equipment = text_list()
    tags = serializers.ListField(child=StrictCharField(max_length=500), max_length=101, required=False)
    gymTopics = serializers.SlugRelatedField(source='gym_topics', slug_field='name', many=True, required=False, queryset=Movement.objects.filter(discipline='gymnastics'))
    barbellTopics = serializers.SlugRelatedField(source='barbell_topics', slug_field='name', many=True, required=False, queryset=Movement.objects.filter(discipline='barbell'))
    gymTypes = type_list('gym_types')
    barbellTypes = type_list('barbell_types')
    publishedOn = OptionalDateField(source='published_on', required=False, allow_null=True)
    weeklyNumber = serializers.IntegerField(source='weekly_number', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)

    class Meta:
        model = Workout
        fields = ['id','name','entryType','collection','category','format','rounds','formatConfig','formatFeatures','duration','durationMax','cap','description','workoutDescription','movements','equipment','tags','gymTopics','gymTypes','barbellTopics','barbellTypes','publishedOn','weeklyNumber','load','scaling','score','source','notes','status','createdAt','updatedAt']
        read_only_fields = ['id']

    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError({'non_field_errors':['Expected a JSON object.']})
        data = dict(data)
        for key in ('name', 'description', 'workoutDescription', 'scaling', 'notes', 'load'):
            if isinstance(data.get(key), str):
                original = data[key]
                updated = re.sub(r'\bFan Bike\b', 'Air Bike (Echo / Assault Bike)', original, flags=re.IGNORECASE)
                limit = self.fields[key].max_length
                data[key] = re.sub(r'\bFan Bike\b', 'Air Bike', original, flags=re.IGNORECASE) if limit and len(updated) > limit else updated
        if isinstance(data.get('gymTopics'), list):
            data['gymTopics'] = [GYM_TOPIC_ALIASES.get(value, value) if isinstance(value, str) else value for value in data['gymTopics']]
        if isinstance(data.get('formatFeatures'), list):
            data['formatFeatures'] = [value for value in data['formatFeatures'] if value not in ('Interruptions', 'Interruption', 'interuptions', 'Unterbrechungen')]
        old_type = data.pop('entryType', None)
        if isinstance(data.get('category'), str):
            original = data['category']
            data['category'] = original if original in CATEGORIES else LEGACY_CATEGORIES.get(original, original)
            if old_type in ('exercise', 'skill', 'strength') and original in LEGACY_CATEGORIES and original not in CATEGORIES and original not in RETIRED_CATEGORIES:
                types = data.get('gymTypes', []) + data.get('barbellTypes', []) if isinstance(data.get('gymTypes', []), list) and isinstance(data.get('barbellTypes', []), list) else []
                data['category'] = 'Strength' if old_type == 'strength' or 'Strength' in types else 'Skill'
        if isinstance(data.get('format'), str):
            data['format'] = LEGACY_FORMATS.get(data['format'], data['format'])
        invalid = set(data) - {k for k,v in self.fields.items() if not v.read_only}
        if invalid:
            raise serializers.ValidationError({k:['Unknown or read-only field.'] for k in sorted(invalid)})
        return super().to_internal_value(data)

    def validate(self, attrs):
        def current(key, default=None):
            if key in attrs:
                return attrs[key]
            if self.instance is None:
                return default
            value = getattr(self.instance, key)
            return list(value.all()) if key.endswith('_topics') else value
        errors = {}
        low, high, cap = current('duration'), current('duration_max'), current('cap')
        if high is not None and low is None:
            errors['duration'] = ['Enter Duration From as well.']
        if low is not None and high is not None and high < low:
            errors['durationMax'] = ['Duration To must be at least Duration From.']
        if cap is not None and max(low or 0, high or 0) > cap:
            errors['cap'] = ['Time Cap must be at least Duration To (or the fixed Duration).']
        rounds = current('rounds')
        if current('format') == 'Rounds For Time' and rounds is None:
            errors['rounds'] = ['Select the number of rounds.']
        elif current('format') != 'Rounds For Time':
            attrs['rounds'] = None
        config = current('format_config', {})
        fmt = current('format')
        if 'format' in attrs and self.instance and fmt != self.instance.format and 'format_config' not in attrs:
            config = {}
            attrs['format_config'] = {}
        if not isinstance(config, dict):
            errors['formatConfig'] = ['Expected an interval configuration object.']
        elif config:
            ranges = {'workSeconds': (1, 86400), 'sets': (1, 100), 'restSeconds': (0, 3600)} if fmt == 'AMRAP' else {'intervalSeconds': (1, 3600), 'totalSeconds': (1, 86400)} if fmt == 'EMOM' else {}
            if set(config) != set(ranges) or any(type(config[key]) is not int or not low <= config[key] <= high for key, (low, high) in ranges.items()):
                errors['formatConfig'] = ['Supply valid whole-second times and set count for this format.']
            elif fmt == 'EMOM' and config['totalSeconds'] % config['intervalSeconds']:
                errors['formatConfig'] = ['EMOM total duration must contain a whole number of intervals.']
        collection = current('collection')
        for domain, short in [('gym','gym'),('barbell','barbell')]:
            types = current(f'{domain}_types', [])
            topics = current(f'{domain}_topics', [])
            field = f'{short}Types'
            if collection == ('gymnastics' if domain == 'gym' else 'barbell') and not types:
                errors[field] = ['Select at least one training type.']
            if len(types) != len(set(types)):
                errors[field] = ['Duplicate values are not allowed.']
            if len(topics) != len(set(t.pk for t in topics)):
                errors[f'{short}Topics'] = ['Duplicate values are not allowed.']
        if collection == 'daily':
            if current('status', 'Entwurf') == 'Bereit' and not current('published_on'):
                errors['publishedOn'] = ['Choose the release date before marking a weekly workout Ready.']
        elif current('published_on'):
            errors['publishedOn'] = ['A publication date is only available for Metcon of the Week.']
        equipment = normalize_equipment(current('equipment', []))
        if collection == 'erg':
            allowed = set(EQUIPMENT_GROUPS['Cardio']) | {'Floor', 'Open Space', 'None', 'Mat'}
            if any(value not in allowed for value in equipment):
                errors['equipment'] = ['Erg Only contains monostructural work: run, row, ski or bike; no weights or gymnastics equipment.']
            if current('gym_types', []) or current('gym_topics', []) or current('barbell_types', []) or current('barbell_topics', []):
                errors['collection'] = ['Erg Only cannot have Gymnastics or Barbell assignments.']
        if collection == 'bodyweight':
            loaded = set(EQUIPMENT_GROUPS['Free Weights'] + EQUIPMENT_GROUPS['Odd Objects'] + EQUIPMENT_GROUPS['Cardio'] + ['Weight Vest', 'Wall Ball'])
            if any(value in loaded for value in equipment) or current('barbell_types', []) or current('barbell_topics', []):
                errors['equipment'] = ['Bodyweight uses bodyweight resistance, without external weights or Barbell assignments.']
        if errors:
            raise serializers.ValidationError(errors)
        for key in ('movements', 'equipment'):
            if key in attrs:
                attrs[key] = normalize_equipment(attrs[key]) if key == 'equipment' else list(dict.fromkeys(EQUIPMENT_ALIASES.get(value, value) for value in attrs[key]))
        focus = CATEGORY_FOCUS.get(self.initial_data.get('category'))
        if 'tags' in attrs or focus:
            values = list(attrs.get('tags', self.instance.tags if self.instance else []))
            if focus:
                values.append(focus)
            try:
                attrs['tags'], inferred_features = normalize_focus(values)
            except ValueError as error:
                raise serializers.ValidationError({'tags':[str(error)]})
            if inferred_features:
                attrs['format_features'] = list(dict.fromkeys([*current('format_features', []), *inferred_features]))
        if 'format_features' in attrs:
            attrs['format_features'] = list(dict.fromkeys(attrs['format_features']))
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['publishedOn'] = data['publishedOn'] or ''
        return data


from workout_app.models import WorkoutLog

class WorkoutLogSerializer(serializers.ModelSerializer):
    workoutId = serializers.PrimaryKeyRelatedField(source='workout', queryset=Workout.objects.all(), required=False)
    timerMode = serializers.ChoiceField(choices=['stopwatch','countdown','emom','amrap','intervals'], write_only=True, required=False)
    workoutName = serializers.CharField(source='workout_name', read_only=True)
    scoreType = serializers.CharField(source='score_type', read_only=True)
    prescription = serializers.CharField(read_only=True)
    performedOn = serializers.DateField(source='performed_on')
    result = StrictCharField(max_length=500)
    notes = StrictCharField(max_length=3000, allow_blank=True, required=False)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    class Meta:
        model = WorkoutLog
        fields = ['id','workoutId','timerMode','workoutName','scoreType','prescription','performedOn','result','scaling','notes','createdAt','updatedAt']
        read_only_fields = ['id']

    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError({'non_field_errors':['Expected a JSON object.']})
        allowed = {key for key, field in self.fields.items() if not field.read_only}
        invalid = set(data) - allowed
        if invalid:
            raise serializers.ValidationError({key:['Unknown or read-only field.'] for key in invalid})
        if self.instance and ('workoutId' in data or 'timerMode' in data):
            raise serializers.ValidationError({'workoutId':['The logged workout cannot be changed.']})
        return super().to_internal_value(data)

    def validate(self, attrs):
        if not self.instance and (('workout' in attrs) == ('timerMode' in attrs)):
            raise serializers.ValidationError({'workoutId':['Choose a workout or a standalone timer mode.']})
        return attrs

    def validate_workoutId(self, value):
        user = self.context['request'].user
        from workout_app.visibility import visible_workouts
        if not visible_workouts(user).filter(pk=value.pk).exists():
            raise serializers.ValidationError('This workout is not available.')
        return value

    def validate_performedOn(self, value):
        from django.utils import timezone
        if value > timezone.localdate():
            raise serializers.ValidationError('The training date cannot be in the future.')
        return value
