import uuid
from django.db import models
from django.conf import settings
from .constants import COLLECTIONS, ENTRY_TYPES, FORMATS, LEGACY_SUPPORTED_FORMATS

def workout_id():
    return str(uuid.uuid4())

class Category(models.Model):
    """A named workout category, shared by every library user."""
    name = models.CharField(max_length=100, unique=True)
    def __str__(self):
        return self.name

class Movement(models.Model):
    """An explicitly selected gymnastics or barbell focus."""
    name = models.CharField(max_length=100)
    discipline = models.CharField(max_length=20, choices=[('gymnastics','Gymnastics'),('barbell','Barbell')])
    class Meta:
        constraints = [models.UniqueConstraint(fields=['name','discipline'], name='movement_name_per_discipline')]
    def __str__(self):
        return f'{self.name} ({self.discipline})'

class Workout(models.Model):
    """A shared workout or drill with independent training types and focus relations."""
    id = models.CharField(primary_key=True, max_length=64, default=workout_id, editable=False)
    name = models.CharField(max_length=160)
    collection = models.CharField(max_length=20, choices=list(COLLECTIONS.items()))
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='workouts')
    format = models.CharField(max_length=40, choices=[(x,x) for x in FORMATS + LEGACY_SUPPORTED_FORMATS])
    rounds = models.PositiveSmallIntegerField(null=True, blank=True)
    format_config = models.JSONField(default=dict, blank=True)
    format_features = models.JSONField(default=list, blank=True)
    duration = models.FloatField(null=True, blank=True)
    duration_max = models.FloatField(null=True, blank=True)
    cap = models.FloatField(null=True, blank=True)
    description = models.TextField(max_length=15000)
    workout_description = models.TextField(max_length=5000, blank=True, default='')
    movements = models.JSONField(default=list, blank=True)
    equipment = models.JSONField(default=list, blank=True)
    tags = models.JSONField(default=list, blank=True)
    gym_topics = models.ManyToManyField(Movement, blank=True, related_name='gym_workouts', limit_choices_to={'discipline':'gymnastics'})
    gym_types = models.JSONField(default=list, blank=True)
    barbell_topics = models.ManyToManyField(Movement, blank=True, related_name='barbell_workouts', limit_choices_to={'discipline':'barbell'})
    barbell_types = models.JSONField(default=list, blank=True)
    published_on = models.DateField(null=True, blank=True)
    weekly_number = models.PositiveIntegerField(null=True, blank=True, unique=True)
    load = models.CharField(max_length=500, blank=True)
    scaling = models.TextField(max_length=3000, blank=True)
    score = models.CharField(max_length=500, blank=True)
    source = models.CharField(max_length=500, blank=True)
    notes = models.TextField(max_length=5000, blank=True)
    status = models.CharField(max_length=10, choices=[('Entwurf','Entwurf'),('Bereit','Bereit')], default='Entwurf')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['-created_at','id']
    def __str__(self):
        return self.name

    def prescription_snapshot(self):
        c = self.format_config
        clock = lambda seconds: f'{seconds // 60}:{seconds % 60:02d}'
        heading = ''
        if self.format == 'AMRAP' and c:
            work = clock(c['workSeconds']) if c['workSeconds'] % 60 else str(c['workSeconds'] // 60)
            heading = f"AMRAP {work}'"
            if c['sets'] > 1:
                heading += f" × {c['sets']} · Rest {clock(c['restSeconds'])} between sets"
        elif self.format == 'EMOM' and c:
            interval = c['intervalSeconds']
            heading = 'EMOM' if interval == 60 else f'E{interval // 60}MOM' if interval % 60 == 0 else f'Every {clock(interval)}'
            heading += f" · {clock(c['totalSeconds'])} total"
        features = [value for value in self.format_features if value != self.format]
        if features:
            heading = (heading or self.format) + ' · ' + ' · '.join(features)
        return heading + '\n' + self.description if heading else self.description


class Favorite(models.Model):
    """A private bookmark belonging to one athlete, synchronized across devices."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    workout = models.ForeignKey(Workout, on_delete=models.CASCADE)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'workout'], name='one_favorite_per_user_workout')]


class WorkoutLog(models.Model):
    """An athlete's private result; snapshots preserve context after library edits or deletion."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    workout = models.ForeignKey(Workout, null=True, on_delete=models.SET_NULL)
    workout_name = models.CharField(max_length=160)
    prescription = models.TextField(max_length=15000)
    score_type = models.CharField(max_length=500, blank=True)
    performed_on = models.DateField()
    result = models.CharField(max_length=500)
    scaling = models.CharField(max_length=10, choices=[('rx', 'Rx'), ('scaled', 'Scaled')], default='rx')
    notes = models.TextField(max_length=3000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['-performed_on', '-created_at']
