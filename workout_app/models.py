import uuid
from django.db import models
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
    duration = models.FloatField(null=True, blank=True)
    cap = models.FloatField(null=True, blank=True)
    description = models.TextField(max_length=15000)
    movements = models.JSONField(default=list, blank=True)
    equipment = models.JSONField(default=list, blank=True)
    tags = models.JSONField(default=list, blank=True)
    gym_topics = models.ManyToManyField(Movement, blank=True, related_name='gym_workouts', limit_choices_to={'discipline':'gymnastics'})
    gym_types = models.JSONField(default=list, blank=True)
    barbell_topics = models.ManyToManyField(Movement, blank=True, related_name='barbell_workouts', limit_choices_to={'discipline':'barbell'})
    barbell_types = models.JSONField(default=list, blank=True)
    published_on = models.DateField(null=True, blank=True)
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
