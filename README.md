# Sistema Escolar — Backend

API del sistema escolar, desarrollada con Django 5 y Django REST Framework. Gestiona autenticación y operaciones CRUD para administradores, maestros y alumnos.

## Requisitos

- Python 3.12
- MySQL compatible con el proyecto

## Instalación y ejecución local (Windows PowerShell)

1. Crea y activa un entorno virtual:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Instala dependencias:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Configura la clave de desarrollo y conexión a MySQL en la sesión actual. Usa tus propios valores locales; no los guardes en Git:

   ```powershell
   $env:DJANGO_SECRET_KEY = 'cambiar-en-desarrollo'
   $env:DJANGO_DEBUG = 'true'
   $env:DB_NAME = 'nombre_de_base'
   $env:DB_USER = 'usuario_local'
   $env:DB_PASSWORD = 'contraseña_local'
   $env:DB_HOST = '127.0.0.1'
   $env:DB_PORT = '3306'
   ```

   Para usar un archivo local `my.cnf` en vez de las variables `DB_*`, deja `DB_NAME` sin definir. Ese archivo está ignorado por Git y no debe publicarse. En producción, define también `DJANGO_ALLOWED_HOSTS` y `CORS_ALLOWED_ORIGINS` con los dominios reales; nunca uses la clave de desarrollo.

4. Aplica migraciones y arranca la API:

   ```powershell
   python manage.py migrate
   python manage.py runserver
   ```

   La API local queda disponible en `http://127.0.0.1:8000/`. El frontend de desarrollo usa `http://127.0.0.1:8000` como URL base.

## Despliegue en Render con PostgreSQL (Neon)

Render puede instalar las dependencias desde `requirements.txt`. Configura estos comandos:

- **Build:** `pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate`
- **Start:** `gunicorn sistema_escolar_backend.wsgi:application`

En las variables privadas del servicio configura `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS` con el dominio de Render y `CORS_ALLOWED_ORIGINS` con el origen del frontend. Para la base de datos, usa la URL privada de Neon en `DATABASE_URL`; la aplicación valida que sea PostgreSQL y exige SSL. También se admite la configuración por `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` y opcionalmente `POSTGRES_PORT` (predeterminado `5432`), igualmente con SSL requerido.

No escribas estas credenciales en el repositorio. WhiteNoise sirve los archivos estáticos en producción; el entorno local conserva su comportamiento de estáticos de Django.

## Credenciales de prueba

Estos datos son **ejemplos**, no cuentas creadas ni credenciales de despliegue. Crea las cuentas de prueba y sustituye los correos por los que uses:

| Rol | Correo de ejemplo | Contraseña de ejemplo |
| --- | --- | --- |
| Administrador | `admin.demo@ejemplo.com` | `DemoPass123!` |
| Maestro | `maestro.demo@ejemplo.com` | `DemoPass123!` |
| Alumno | `alumno.demo@ejemplo.com` | `DemoPass123!` |

No reutilices esta contraseña en producción.

## Declaración de uso de IA

Se usaron Gemini y el asistente de VS Code como apoyo para depuración, validación de flujos CRUD, pruebas y documentación. Las modificaciones y resultados se revisaron en el proyecto.
