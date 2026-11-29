from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from sistema_escolar_backend.models import Alumnos
from sistema_escolar_backend.serializers import AlumnoSerializer, UserSerializer
from sistema_escolar_backend.views.comun import (
    CAMPOS_USUARIO,
    a_fecha,
    mayusculas,
    respuesta_faltantes,
)

ROL = "alumno"


class AlumnosAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        alumnos = Alumnos.objects.filter(user__is_active=True).order_by("id")
        return Response(AlumnoSerializer(alumnos, many=True).data, status=status.HTTP_200_OK)


class AlumnosView(generics.CreateAPIView):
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
