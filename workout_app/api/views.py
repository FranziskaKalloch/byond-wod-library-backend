from django.db import transaction
from rest_framework import generics
from rest_framework.permissions import BasePermission, IsAuthenticated, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView
from workout_app.models import Workout, Category, Movement
from workout_app.constants import ENTRY_TYPES, COLLECTIONS, CATEGORIES, TRAINING_TYPES, FORMATS, SCORE_OPTIONS, FOCUS_OPTIONS, EQUIPMENT_GROUPS
from .serializers import WorkoutSerializer

class AdminWritesOnly(BasePermission):
    message = 'Only an admin can add, edit or delete workouts.'
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or (request.user.is_active and request.user.is_superuser)

class WorkoutQueryset:
    serializer_class = WorkoutSerializer
    permission_classes = [IsAuthenticated, AdminWritesOnly]
    queryset = Workout.objects.select_related('category').prefetch_related('gym_topics','barbell_topics')
    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save()
    @transaction.atomic
    def perform_update(self, serializer):
        serializer.save()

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
        return Response({'movements':list(Movement.objects.order_by('pk').values('id','name','discipline'))})

class Options(APIView):
    def get(self, request):
        return Response({'workoutTypes':CATEGORIES, 'entryTypes':[{'value':k,'label':v} for k,v in ENTRY_TYPES.items()], 'collections':[{'value':k,'label':v} for k,v in COLLECTIONS.items()], 'trainingTypes':TRAINING_TYPES, 'formats':FORMATS, 'scoreOptions':SCORE_OPTIONS, 'focusOptions':FOCUS_OPTIONS, 'equipmentGroups':EQUIPMENT_GROUPS})
