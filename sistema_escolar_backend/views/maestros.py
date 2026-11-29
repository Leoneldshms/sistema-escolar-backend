from django.db.models import *
from django.db import IntegrityError, transaction
from sistema_escolar_backend.serializers import UserSerializer
from sistema_escolar_backend.serializers import *
from sistema_escolar_backend.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group

class MaestroCreateView(APIView):
    def post(self, request):
        data = request.data
        email = data.get('email')
        if not isinstance(email, str) or not email.strip():
            return Response({'email': 'El correo electrónico es obligatorio.'}, status=status.HTTP_400_BAD_REQUEST)

        email = email.strip()
        if len(email) > 150:
            return Response({'email': 'El correo electrónico no puede exceder 150 caracteres.'}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            return Response({'email': 'Ya existe una cuenta con ese correo electrónico.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Usamos transaction.atomic() para asegurar que si algo falla, 
            # no se guarde el usuario a medias en la base de datos.
            with transaction.atomic():
                # 1. Creamos el usuario base de Django para la autenticación
                user = User.objects.create_user(
                    username=email,
                    password=data.get('password'),
                    first_name=data.get('first_name'),
                    last_name=data.get('last_name'),
                    email=email
                )
                
                # 2. Creamos el perfil de maestro asociado a ese usuario con los campos de tu modelo
                maestro = Maestros.objects.create(
                    user=user,
                    id_trabajador=data.get('id_trabajador'),
                    fecha_nacimiento=data.get('fecha_nacimiento'),
                    telefono=data.get('telefono'),
                    rfc=data.get('rfc'),
                    cubiculo=data.get('cubiculo'),
                    area_investigacion=data.get('area_investigacion'),
                    materias=data.get('materias')
                    
                )
            
            # Si todo sale bien, serializamos usando el MaestroSerializer y respondemos con 201
            serializer = MaestroSerializer(maestro)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except IntegrityError:
            return Response(
                {'email': 'Ya existe una cuenta con ese correo electrónico.'},
                status=status.HTTP_400_BAD_REQUEST
            )