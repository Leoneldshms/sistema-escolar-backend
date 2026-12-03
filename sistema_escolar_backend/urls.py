from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from sistema_escolar_backend.views import administradores, alumnos, auth, graficas, maestros

urlpatterns = [
    path('panel/', admin.site.urls),
    path('admin/', administradores.AdminView.as_view()),
    path('lista-admins/', administradores.AdminAll.as_view()),
    path('alumnos/', alumnos.AlumnosView.as_view()),
    path('lista-alumnos/', alumnos.AlumnosAll.as_view()),
    path('maestros/', maestros.MaestrosView.as_view()),
    path('lista-maestros/', maestros.MaestrosAll.as_view()),
    path('estadisticas/', graficas.EstadisticasView.as_view()),
    path('login/', auth.CustomAuthToken.as_view()),
    path('verificar-sesion/', auth.VerificarSesion.as_view()),
    path('logout/', auth.Logout.as_view()),
    path('api/v1/alumnos/registrar/', alumnos.AlumnosView.as_view(), name='registrar_alumno'),
    path('api/v1/maestros/registrar/', maestros.MaestrosView.as_view(), name='registrar_maestro'),
    path('api/v1/admin/registrar/', administradores.AdminView.as_view(), name='registrar_admin'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
