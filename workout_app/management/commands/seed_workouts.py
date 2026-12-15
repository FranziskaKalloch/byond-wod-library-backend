import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from workout_app.models import Workout
from workout_app.api.serializers import WorkoutSerializer

class Command(BaseCommand):
    help = 'Import the five original workouts once, preserving existing IDs and edits.'

    @transaction.atomic
    def handle(self, *args, **options):
        records = json.loads((Path(__file__).parents[2] / 'data' / 'initial_workouts.json').read_text())
        count = 0
        for record in records:
            record = dict(record)
            pk = record.pop('id')
            if Workout.objects.filter(pk=pk).exists():
                continue
            serializer = WorkoutSerializer(data=record)
            if not serializer.is_valid():
                raise CommandError(str(serializer.errors))
            serializer.save(id=pk)
            count += 1
        self.stdout.write(self.style.SUCCESS(f'{count} Workouts importiert; vorhandene Einträge unverändert.'))
