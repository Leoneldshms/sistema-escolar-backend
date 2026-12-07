from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from sistema_escolar_backend.models import Maestros
from sistema_escolar_backend.serializers import MaestroSerializer, UserSerializer
from sistema_escolar_backend.views.comun import (
    CAMPOS_USUARIO,
    a_fecha,
    filtrar_y_ordenar,
    mayusculas,
    respuesta_faltantes,
    buscar_perfil,
    prohibido,
    rol_de,
)

ROL = "maestro"
ROL_ADMIN = "administrador"

def puede_gestionar(user, maestro):
    # Un administrador gestiona a cualquier maestro; un maestro solo su propio registro
    return rol_de(user) == ROL_ADMIN or (rol_de(user) == ROL and maestro.user_id == user.id)


class MaestrosAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        maestros = filtrar_y_ordenar(
            Maestros.objects.filter(user__is_active=True).select_related("user"),
            request.query_params,
            campos_busqueda=[
                "user__first_name",
                "user__last_name",
                "user__email",
                "id_trabajador",
                "rfc",
                "cubiculo",
                "area_investigacion",
            ],
            filtros={
                "id_trabajador": "id_trabajador__icontains",
                "area_investigacion": "area_investigacion__icontains",
                "cubiculo": "cubiculo__icontains",
            },
            orden_permitido={
                "id": "id",
                "nombre": "user__first_name",
                "apellido": "user__last_name",
                "email": "user__email",
                "id_trabajador": "id_trabajador",
                "area_investigacion": "area_investigacion",
                "creation": "creation",
            },
        )
        lista = MaestroSerializer(maestros, many=True).data
        return Response(lista, 200)

class MaestrosView(generics.CreateAPIView):
    def get_permissions(self):
        if self.request.method in ("GET", "PUT", "DELETE"):
            return [permissions.IsAuthenticated()]
        return []

    #Obtener un maestro por id (GET /maestros/?id=)
    def get(self, request, *args, **kwargs):
        if rol_de(request.user) not in (ROL_ADMIN, ROL):
            return prohibido("No tienes permiso para consultar maestros")
        maestro, error = buscar_perfil(Maestros, request.query_params.get("id"))
        if error:
            return error
        if not puede_gestionar(request.user, maestro):
            return prohibido("No tienes permiso para ver este maestro")
        return Response(MaestroSerializer(maestro).data, 200)

    #Actualizar datos de un maestro (PUT /maestros/); el email y la contraseña no se modifican
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        if rol_de(request.user) not in (ROL_ADMIN, ROL):
            return prohibido("No tienes permiso para editar maestros")
        maestro, error = buscar_perfil(Maestros, request.data.get("id"))
        if error:
            return error
        if not puede_gestionar(request.user, maestro):
            return prohibido("No tienes permiso para editar este maestro")
        error = respuesta_faltantes(request.data, ["first_name", "last_name"])
        if error:
            return error
        if not all(
            isinstance(request.data[campo], str) and request.data[campo].strip()
            for campo in ("first_name", "last_name")
        ):
            return Response({"message": "El nombre y los apellidos deben ser texto"}, 400)
        for campo in ("id_trabajador", "telefono", "rfc", "cubiculo", "area_investigacion"):
            valor = request.data.get(campo, getattr(maestro, campo))
            if valor is not None and not isinstance(valor, str):
                return Response({"message": f"El campo {campo} debe ser texto"}, 400)
        materias = request.data.get("materias_array", maestro.materias_array)
        if not isinstance(materias, list) or not all(isinstance(item, str) for item in materias):
            return Response({"message": "materias_array debe ser una lista de textos"}, 400)
        try:
            fecha = a_fecha(request.data.get("fecha_nacimiento"))
        except ValueError as e:
            return Response({"message": str(e)}, 400)
        fecha_nacimiento = fecha.date().isoformat() if fecha else maestro.fecha_nacimiento
        maestro.user.first_name = request.data["first_name"].strip()
        maestro.user.last_name = request.data["last_name"].strip()
        maestro.user.save()

        maestro.id_trabajador = request.data.get("id_trabajador", maestro.id_trabajador)
        maestro.fecha_nacimiento = fecha_nacimiento
        maestro.telefono = request.data.get("telefono", maestro.telefono)
        maestro.rfc = mayusculas(request.data.get("rfc", maestro.rfc))
        maestro.cubiculo = request.data.get("cubiculo", maestro.cubiculo)
        maestro.area_investigacion = request.data.get("area_investigacion", maestro.area_investigacion)
        maestro.materias_array = materias
        maestro.update = timezone.now()
        maestro.save()
        return Response({"message": "Maestro actualizado correctamente", "maestro": MaestroSerializer(maestro).data}, 200)

    #Eliminar por completo un maestro y su usuario (DELETE /maestros/?id=)
    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        if rol_de(request.user) not in (ROL_ADMIN, ROL):
            return prohibido("No tienes permiso para eliminar maestros")
        maestro, error = buscar_perfil(Maestros, request.query_params.get("id"))
        if error:
            return error
        if not puede_gestionar(request.user, maestro):
            return prohibido("No tienes permiso para eliminar este maestro")
        # Al borrar el User se eliminan en cascada su perfil y su token
        maestro.user.delete()
        return Response({"message": "Maestro eliminado correctamente"}, 200)

    #Registrar nuevo usuario maestro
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

        materias = request.data.get("materias_array", [])
        if not isinstance(materias, list) or not all(isinstance(item, str) for item in materias):
            return Response(
                {"message": "materias_array debe ser una lista de textos"},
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
                maestro = Maestros.objects.create(
                    user=user,
                    id_trabajador=request.data.get("id_trabajador"),
                    fecha_nacimiento=fecha_nacimiento,
                    telefono=request.data.get("telefono"),
                    rfc=mayusculas(request.data.get("rfc")),
                    cubiculo=request.data.get("cubiculo"),
                    area_investigacion=request.data.get("area_investigacion"),
                    materias_array=materias,
                )
        except IntegrityError:
            return Response(
                {"message": "El usuario " + email + " ya está registrado"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(MaestroSerializer(maestro).data, status=status.HTTP_201_CREATED)
