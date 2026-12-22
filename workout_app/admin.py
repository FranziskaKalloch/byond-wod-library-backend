from django.contrib import admin
from .models import Category, Movement, Workout

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ['name']

@admin.register(Movement)
class MovementAdmin(admin.ModelAdmin):
    list_display = ['name','discipline']
    list_filter = ['discipline']

@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = ['name','collection','category','status','updated_at']
    list_filter = ['collection','category','status']
    search_fields = ['name','description','workout_description']
    readonly_fields = ['created_at','updated_at']
    def has_add_permission(self, request):
        return request.user.is_superuser
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
