"""One visibility rule for library reads, personal actions and dashboard counts."""
from django.db.models import Q
from django.utils import timezone
from .models import Workout


def visible_workouts(user):
    workouts = Workout.objects.all()
    if user.is_active and user.is_superuser:
        return workouts
    return workouts.filter(status='Bereit').filter(
        ~Q(collection='daily') | Q(published_on__lte=timezone.localdate())
    )
