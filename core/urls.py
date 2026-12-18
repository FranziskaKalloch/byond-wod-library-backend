from django.contrib import admin
from django.urls import path, re_path
from auth_app.views import session_view, login_view, logout_view, register_view
from workout_app.api.views import WorkoutList, WorkoutDetail, Categories, Movements, Options, Favorites, FavoriteDetail, WorkoutLogs, WorkoutLogDetail
from core.api import not_found

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/session', session_view),
    path('api/register', register_view),
    path('api/login', login_view),
    path('api/logout', logout_view),
    path('api/workouts', WorkoutList.as_view()),
    path('api/workouts/<str:pk>', WorkoutDetail.as_view()),
    path('api/favorites', Favorites.as_view()),
    path('api/favorites/<str:pk>', FavoriteDetail.as_view()),
    path('api/logs', WorkoutLogs.as_view()),
    path('api/logs/<uuid:pk>', WorkoutLogDetail.as_view()),
    path('api/categories', Categories.as_view()),
    path('api/movements', Movements.as_view()),
    path('api/options', Options.as_view()),
    re_path(r'^api(?:/.*)?$', not_found),
]

# Production serves the frontend directly through the web server.
from django.conf import settings
if settings.DEBUG:
    from core.frontend import frontend
    urlpatterns += [path('', frontend), path('<path:asset>', frontend)]
