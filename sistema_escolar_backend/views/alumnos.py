from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from sistema_escolar_backend.models import Alumnos
from sistema_escolar_backend.serializers import AlumnoSerializer, UserSerializer
from sistema_escolar_backend.views.comun import (
    CAMPOS_USUARIO,
    a_fecha,
    buscar_perfil,
    entero_validado,
    filtrar_y_ordenar,
    mayusculas,
    prohibido,
    respuesta_faltantes,
    rol_de,
)

ROL = "alumno"
ROL_ADMIN = "administrador"


def puede_gestionar_alumno(user, alumno):
    rol = rol_de(user)
    return rol == ROL_ADMIN or (rol == ROL and alumno.user_id == user.id)


class AlumnosAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        alumnos = filtrar_y_ordenar(
            Alumnos.objects.filter(user__is_active=True).select_related("user"),
            request.query_params,
            campos_busqueda=[
                "user__first_name",
                "user__last_name",
                "user__email",
                "matricula",
                "curp",
                "rfc",
                "ocupacion",
            ],
            filtros={
                "matricula": "matricula__icontains",
                "ocupacion": "ocupacion__icontains",
                "edad": "edad",
                "edad_min": "edad__gte",
                "edad_max": "edad__lte",
            },
            orden_permitido={
                "id": "id",
                "nombre": "user__first_name",
                "apellido": "user__last_name",
                "email": "user__email",
                "matricula": "matricula",
                "edad": "edad",
                "creation": "creation",
            },
        )
        lista = AlumnoSerializer(alumnos, many=True).data
        return Response(lista, 200)


class AlumnosView(generics.CreateAPIView):
    def get_permissions(self):
        if self.request.method in ("GET", "PUT", "DELETE"):
            return [permissions.IsAuthenticated()]
        return []

    def get(self, request, *args, **kwargs):
        if rol_de(request.user) not in (ROL_ADMIN, ROL):
            return prohibido("No tienes permiso para consultar alumnos")
        alumno, error = buscar_perfil(Alumnos, request.query_params.get("id"))
        if error:
            return error
        if not puede_gestionar_alumno(request.user, alumno):
            return prohibido("No tienes permiso para consultar este alumno")
        return Response(AlumnoSerializer(alumno).data, status=status.HTTP_200_OK)

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        if rol_de(request.user) not in (ROL_ADMIN, ROL):
            return prohibido("No tienes permiso para editar alumnos")
        alumno, error = buscar_perfil(Alumnos, request.data.get("id"))
        if error:
            return error
        if not puede_gestionar_alumno(request.user, alumno):
            return prohibido("No tienes permiso para editar este alumno")

        error = respuesta_faltantes(request.data, ["first_name", "last_name"])
        if error:
            return error
        if not all(
            isinstance(request.data[campo], str) and request.data[campo].strip()
            for campo in ("first_name", "last_name")
        ):
            return Response({"message": "El nombre y los apellidos deben ser texto"}, 400)

        for campo in ("matricula", "curp", "rfc", "telefono", "ocupacion"):
            valor = request.data.get(campo, getattr(alumno, campo))
            if valor is not None and not isinstance(valor, str):
                return Response({"message": f"El campo {campo} debe ser texto"}, 400)

        matricula = request.data.get("matricula", alumno.matricula)
        if not matricula or not matricula.isdigit():
            return Response({"message": "La matrícula debe contener solo números"}, 400)

        curp = mayusculas(request.data.get("curp", alumno.curp))
        if curp and len(curp) != 18:
            return Response({"message": "La CURP debe tener 18 caracteres"}, 400)

        rfc = mayusculas(request.data.get("rfc", alumno.rfc))
        if rfc and len(rfc) not in (12, 13):
            return Response({"message": "El RFC debe tener 12 o 13 caracteres"}, 400)

        if "edad" in request.data:
            try:
                edad = entero_validado(request.data["edad"], "edad", minimo=15)
            except ValueError as error:
                return Response({"message": str(error)}, 400)
        else:
            edad = alumno.edad

        if "fecha_nacimiento" in request.data:
            try:
                fecha = a_fecha(request.data["fecha_nacimiento"])
            except ValueError as error:
                return Response({"message": str(error)}, 400)
            fecha_nacimiento = fecha.date().isoformat() if fecha else None
        else:
            fecha_nacimiento = alumno.fecha_nacimiento

        alumno.user.first_name = request.data["first_name"].strip()
        alumno.user.last_name = request.data["last_name"].strip()
        alumno.user.save()

        alumno.matricula = matricula
        alumno.curp = curp
        alumno.rfc = rfc
        alumno.fecha_nacimiento = fecha_nacimiento
        alumno.edad = edad
        alumno.telefono = request.data.get("telefono", alumno.telefono)
        alumno.ocupacion = request.data.get("ocupacion", alumno.ocupacion)
        alumno.update = timezone.now()
        alumno.save()
        return Response(
            {"message": "Alumno actualizado correctamente", "alumno": AlumnoSerializer(alumno).data},
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        if rol_de(request.user) not in (ROL_ADMIN, ROL):
            return prohibido("No tienes permiso para eliminar alumnos")
        alumno, error = buscar_perfil(Alumnos, request.query_params.get("id"))
        if error:
            return error
        if not puede_gestionar_alumno(request.user, alumno):
            return prohibido("No tienes permiso para eliminar este alumno")

        alumno.user.delete()
        return Response(
            {"message": "Alumno eliminado correctamente"},
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        user_serializer = UserSerializer(data=request.data)
        if not user_serializer.is_valid():
            return Response(user_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        error = respuesta_faltantes(request.data, CAMPOS_USUARIO)
        if error:
            return error

        email = request.data["email"].strip()
        if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
            return Response(
                {"message": "El usuario " + email + " ya está registrado"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            fecha_nacimiento = a_fecha(request.data.get("fecha_nacimiento"))
        except ValueError as error:
            return Response({"message": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=request.data["password"],
                    first_name=request.data["first_name"],
                    last_name=request.data["last_name"],
                    is_active=True,
                )
                group, _ = Group.objects.get_or_create(name=ROL)
                group.user_set.add(user)
                alumno = Alumnos.objects.create(
                    user=user,
                    matricula=request.data.get("matricula"),
                    curp=mayusculas(request.data.get("curp")),
                    rfc=mayusculas(request.data.get("rfc")),
                    fecha_nacimiento=fecha_nacimiento,
                    edad=request.data.get("edad"),
                    telefono=request.data.get("telefono"),
                    ocupacion=request.data.get("ocupacion"),
                )
        except IntegrityError:
            return Response(
                {"message": "El usuario " + email + " ya está registrado"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(AlumnoSerializer(alumno).data, status=status.HTTP_201_CREATED)
