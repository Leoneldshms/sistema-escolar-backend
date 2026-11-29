from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from .views.bootstrap import VersionView
from sistema_escolar_backend.views import users
from sistema_escolar_backend.views import auth

# Importa tus vistas correctamente
from .views.alumnos import AlumnoCreateView
from .views.maestros import MaestroCreateView 

urlpatterns = [
    # Create Admin (Vista clásica de la plataforma)
    path('admin/', users.AdminView.as_view()),
    
    # Login
    path('login/', auth.CustomAuthToken.as_view()),
    
    # Logout
    path('logout/', auth.Logout.as_view()),
        
    # Registro de alumnos
    path('api/v1/alumnos/registrar/', AlumnoCreateView.as_view(), name='registrar_alumno'),
    
    # Registro de maestros
    path('api/v1/maestros/registrar/', MaestroCreateView.as_view(), name='registrar_maestro'),
    
    # Registro de administradores
    path('api/v1/admin/registrar/', users.AdminView.as_view(), name='registrar_admin')
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)