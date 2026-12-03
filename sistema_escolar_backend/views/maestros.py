from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.db.models import Q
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
)

ROL = "maestro"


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
                "edad": "edad",
                "edad_min": "edad__gte",
                "edad_max": "edad__lte",
            },
            orden_permitido={
                "id": "id",
                "nombre": "user__first_name",
                "apellido": "user__last_name",
                "email": "user__email",
                "id_trabajador": "id_trabajador",
                "area_investigacion": "area_investigacion",
                "edad": "edad",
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
