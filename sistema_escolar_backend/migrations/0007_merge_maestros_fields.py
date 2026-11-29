import json

from django.db import migrations, models


def mover_materias(apps, schema_editor):
    Maestros = apps.get_model("sistema_escolar_backend", "Maestros")
    db_alias = schema_editor.connection.alias

    for maestro in Maestros.objects.using(db_alias).only("pk", "materias").iterator():
        value = maestro.materias
        if not value:
            materias = []
        else:
            try:
                parsed = json.loads(value)
            except (TypeError, ValueError):
                parsed = None
            materias = parsed if isinstance(parsed, list) and all(
                isinstance(item, str) for item in parsed
            ) else [value]

        maestro.materias_array = materias
        maestro.save(using=db_alias, update_fields=["materias_array"])


def restaurar_materias(apps, schema_editor):
    Maestros = apps.get_model("sistema_escolar_backend", "Maestros")
    db_alias = schema_editor.connection.alias

    for maestro in Maestros.objects.using(db_alias).only("pk", "materias_array").iterator():
        maestro.materias = json.dumps(maestro.materias_array, ensure_ascii=False)
        maestro.save(using=db_alias, update_fields=["materias"])


class Migration(migrations.Migration):

    dependencies = [
        ("sistema_escolar_backend", "0006_maestros_materias"),
    ]

    operations = [
        migrations.AddField(
            model_name="maestros",
            name="materias_array",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.RunPython(mover_materias, restaurar_materias),
        migrations.RemoveField(
            model_name="maestros",
            name="materias",
        ),
        migrations.AlterField(
            model_name="maestros",
            name="area_investigacion",
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
    ]
