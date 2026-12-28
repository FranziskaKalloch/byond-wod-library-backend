from django.db import transaction
from django.db.models import Max, Count
from rest_framework import generics
from rest_framework.permissions import BasePermission, IsAuthenticated, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView
from workout_app.models import Workout, Category, Movement
from workout_app.constants import ENTRY_TYPES, COLLECTIONS, CATEGORIES, TRAINING_TYPES, FORMATS, SCORE_OPTIONS, FOCUS_OPTIONS, EQUIPMENT_GROUPS, FORMAT_FEATURES, GYM_TOPICS, BARBELL_TOPICS
from .serializers import WorkoutSerializer

from workout_app.visibility import visible_workouts

class AdminWritesOnly(BasePermission):
    message = 'Only an admin can add, edit or delete workouts.'
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or (request.user.is_active and request.user.is_superuser)

class WorkoutQueryset:
    serializer_class = WorkoutSerializer
    permission_classes = [IsAuthenticated, AdminWritesOnly]
    queryset = Workout.objects.select_related('category').prefetch_related('gym_topics','barbell_topics')
    def get_queryset(self):
        return visible_workouts(self.request.user).select_related('category').prefetch_related('gym_topics', 'barbell_topics')
    def save_workout(self, serializer):
        instance = serializer.instance
        collection = serializer.validated_data.get('collection', instance.collection if instance else None)
        number = instance.weekly_number if instance else None
        if collection == 'daily' and number is None:
            number = (Workout.objects.aggregate(last=Max('weekly_number'))['last'] or 0) + 1
        elif collection != 'daily':
            number = None
        serializer.save(weekly_number=number)
    @transaction.atomic
    def perform_create(self, serializer):
        self.save_workout(serializer)
    @transaction.atomic
    def perform_update(self, serializer):
        self.save_workout(serializer)

class WorkoutList(WorkoutQueryset, generics.ListCreateAPIView):
    def list(self, request, *args, **kwargs):
        return Response({'workouts':self.get_serializer(self.get_queryset(), many=True).data})

class WorkoutDetail(WorkoutQueryset, generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ['get','patch','delete','head','options']

class Categories(APIView):
    def get(self, request):
        catalog = {item['name']: item for item in Category.objects.values('id','name')}
        return Response({'categories':[catalog[name] for name in CATEGORIES if name in catalog]})

class Movements(APIView):
    def get(self, request):
        rows = list(Movement.objects.order_by('pk').values('id','name','discipline'))
        order = {(discipline, name): index for discipline, names in [('gymnastics', GYM_TOPICS), ('barbell', BARBELL_TOPICS)] for index, name in enumerate(names)}
        rows.sort(key=lambda row: (row['discipline'] != 'gymnastics', order.get((row['discipline'], row['name']), 10000), row['name']))
        return Response({'movements':rows})

class Options(APIView):
    def get(self, request):
        return Response({'workoutTypes':CATEGORIES, 'entryTypes':[{'value':k,'label':v} for k,v in ENTRY_TYPES.items()], 'collections':[{'value':k,'label':v} for k,v in COLLECTIONS.items()], 'trainingTypes':TRAINING_TYPES, 'formats':FORMATS, 'scoreOptions':SCORE_OPTIONS, 'focusOptions':FOCUS_OPTIONS, 'formatFeatures':FORMAT_FEATURES, 'equipmentGroups':EQUIPMENT_GROUPS})


from django.shortcuts import get_object_or_404
from rest_framework import serializers
from workout_app.models import Favorite, WorkoutLog
from .serializers import WorkoutLogSerializer

class Favorites(APIView):
    def get(self, request):
        return Response({'favorites':list(Favorite.objects.filter(user=request.user, workout__in=visible_workouts(request.user)).values_list('workout_id', flat=True))})

class FavoriteDetail(APIView):
    def put(self, request, pk):
        workout = get_object_or_404(visible_workouts(request.user), pk=pk)
        if not isinstance(request.data, dict) or set(request.data) != {'favorite'} or type(request.data['favorite']) is not bool:
            raise serializers.ValidationError({'favorite':['Send a boolean favorite value.']})
        if request.data['favorite']:
            Favorite.objects.get_or_create(user=request.user, workout=workout)
        else:
            Favorite.objects.filter(user=request.user, workout=workout).delete()
        return Response({'workoutId':pk, 'favorite':request.data['favorite']})

class LogQueryset:
    serializer_class = WorkoutLogSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        return WorkoutLog.objects.filter(user=self.request.user)

class WorkoutLogs(LogQueryset, generics.ListCreateAPIView):
    def list(self, request, *args, **kwargs):
        return Response({'logs':self.get_serializer(self.get_queryset(), many=True).data})
    def perform_create(self, serializer):
        workout = serializer.validated_data.get('workout')
        if workout:
            serializer.save(user=self.request.user, workout_name=workout.name,
                            prescription=workout.prescription_snapshot(), score_type=workout.score)
        else:
            mode = serializer.validated_data.pop('timerMode')
            name = {'stopwatch':'For Time', 'countdown':'Countdown', 'emom':'EMOM',
                    'amrap':'AMRAP', 'intervals':'Tabata / Custom Intervals'}[mode]
            serializer.save(user=self.request.user, workout=None, workout_name=name + ' · Timer',
                            prescription='Standalone ' + name + ' timer session.',
                            score_type='Rounds + Reps' if mode == 'amrap' else 'Timer Time')

class WorkoutLogDetail(LogQueryset, generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ['get','patch','delete','head','options']

class Dashboard(APIView):
    """Return only the signed-in athlete's summary and five latest training results."""
    permission_classes = [IsAuthenticated]
    def get(self, request):
        logs = WorkoutLog.objects.filter(user=request.user)
        counts = dict(logs.exclude(workout_id=None).order_by().values('workout_id').annotate(total=Count('pk')).values_list('workout_id', 'total'))
        recent = []
        seen = set()
        for entry in logs.exclude(workout_id=None).iterator():
            if entry.workout_id in seen:
                continue
            seen.add(entry.workout_id)
            recent.append({**WorkoutLogSerializer(entry).data, 'completionCount': counts[entry.workout_id]})
            if len(recent) == 5:
                break
        return Response({
            'summary': {
                'totalLogs': logs.count(),
                'completedWorkouts': len(counts),
                'favorites': Favorite.objects.filter(user=request.user, workout__in=visible_workouts(request.user)).count(),
                'availableWorkouts': visible_workouts(request.user).count(),
            },
            'recentLogs': WorkoutLogSerializer(logs[:5], many=True).data,
            'recentCompleted': recent,
        })
