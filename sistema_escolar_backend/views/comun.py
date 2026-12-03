from datetime import datetime

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

CAMPOS_USUARIO = ["first_name", "last_name", "email", "password"]


def campos_faltantes(data, campos):
    return [c for c in campos if data.get(c) in (None, "")]


def respuesta_faltantes(data, campos):
    # Devuelve un 400 con los campos que faltan, o None si todo viene completo
    faltan = campos_faltantes(data, campos)
    if faltan:
        return Response({"message": "Faltan campos obligatorios: " + ", ".join(faltan)}, 400)
    return None


def a_fecha(valor):
    # Convierte "2000-01-01" o ISO 8601 a datetime con zona horaria.
    # Lanza ValueError si la fecha es inválida
    if valor in (None, ""):
        return None
    fecha = parse_datetime(str(valor))
    if fecha is None:
        solo_fecha = parse_date(str(valor))
        if solo_fecha is None:
            raise ValueError("Fecha inválida: " + str(valor))
        fecha = datetime.combine(solo_fecha, datetime.min.time())
    if timezone.is_naive(fecha):
        fecha = timezone.make_aware(fecha)
    return fecha


def mayusculas(valor):
    return valor.upper() if isinstance(valor, str) else valor


def filtrar_y_ordenar(
    queryset,
    params,
    campos_busqueda,
    filtros,
    orden_permitido,
    orden_default="id",
):
    busqueda = params.get("search")
    if busqueda:
        consulta = Q()
        for campo in campos_busqueda:
            consulta |= Q(**{f"{campo}__icontains": busqueda})
        queryset = queryset.filter(consulta)

    for parametro, campo in filtros.items():
        valor = params.get(parametro)
        if valor is None or valor == "":
            continue

        try:
            queryset = queryset.filter(**{campo: valor})
        except (ValueError, TypeError, DjangoValidationError) as error:
            raise ValidationError(
                {"detail": f"Valor inválido para el filtro '{parametro}': {error}"}
            ) from error

    campos_orden = []
    ordering = params.get("ordering")
    if ordering:
        for campo_solicitado in ordering.split(","):
            campo_solicitado = campo_solicitado.strip()
            descendente = campo_solicitado.startswith("-")
            nombre_campo = campo_solicitado[1:] if descendente else campo_solicitado
            if nombre_campo not in orden_permitido:
                raise ValidationError(
                    {"detail": f"El campo de ordenamiento '{nombre_campo}' no está permitido."}
                )
            campo = orden_permitido[nombre_campo]
            campos_orden.append(f"-{campo}" if descendente else campo)

    return queryset.order_by(*campos_orden, orden_default)
