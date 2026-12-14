from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('projects.urls')),  # Rutas principales
    path('api/', include('projects.api_urls')),  # Rutas API
]