import django.core.validators
import django.db.models.deletion
import produccion.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Area',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=60, unique=True)),
            ],
            options={
                'verbose_name': 'área',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='TipoTrabajo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=80, unique=True)),
                ('activo', models.BooleanField(default=True)),
            ],
            options={
                'verbose_name': 'tipo de trabajo',
                'verbose_name_plural': 'tipos de trabajo',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='Etapa',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('secuencia', models.PositiveSmallIntegerField()),
                ('nombre', models.CharField(max_length=80)),
                ('area', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='etapas', to='produccion.area', verbose_name='área')),
                ('tipo', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='etapas', to='produccion.tipotrabajo')),
            ],
            options={
                'ordering': ['tipo', 'secuencia'],
            },
        ),
        migrations.CreateModel(
            name='Orden',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(editable=False, max_length=12, null=True, unique=True, verbose_name='código')),
                ('producto', models.CharField(max_length=120)),
                ('cantidad', models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ('tecnica', models.CharField(max_length=80, verbose_name='técnica')),
                ('materiales', models.TextField(blank=True)),
                ('fecha_entrega', models.DateField(verbose_name='fecha de entrega')),
                ('ficha', models.JSONField(blank=True, default=dict)),
                ('estado', models.CharField(choices=[('esperando_diseno', 'Esperando diseño'), ('en_produccion', 'En producción'), ('terminada', 'Terminada')], default='esperando_diseno', max_length=20)),
                ('prioritaria', models.BooleanField(default=False)),
                ('motivo_detencion', models.TextField(blank=True, verbose_name='motivo de detención')),
                ('creada_en', models.DateTimeField(auto_now_add=True)),
                ('actualizada_en', models.DateTimeField(auto_now=True)),
                ('asignado_a', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='asignadas', to=settings.AUTH_USER_MODEL)),
                ('creada_por', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='creadas', to=settings.AUTH_USER_MODEL)),
                ('etapa_actual', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='produccion.etapa')),
                ('tipo', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ordenes', to='produccion.tipotrabajo', verbose_name='tipo de trabajo')),
            ],
            options={
                'verbose_name': 'orden de trabajo',
                'verbose_name_plural': 'órdenes de trabajo',
                'ordering': ['-prioritaria', 'creada_en'],
            },
        ),
        migrations.CreateModel(
            name='Evento',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('accion', models.CharField(choices=[('creada', 'Creada'), ('editada', 'Editada'), ('diseno_subido', 'Diseño subido'), ('diseno_aceptado', 'Diseño aceptado por el cliente'), ('diseno_rechazado', 'Diseño rechazado'), ('a_produccion', 'Pasó a producción'), ('asignada', 'Asignada'), ('avanzada', 'Avanzada'), ('terminada', 'Terminada'), ('detenida', 'Detenida'), ('reanudada', 'Reanudada')], max_length=20, verbose_name='acción')),
                ('detalle', models.JSONField(blank=True, default=dict)),
                ('fecha', models.DateTimeField(auto_now_add=True)),
                ('etapa_destino', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='produccion.etapa')),
                ('etapa_origen', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='produccion.etapa')),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='eventos', to=settings.AUTH_USER_MODEL)),
                ('orden', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='eventos', to='produccion.orden')),
            ],
            options={
                'verbose_name_plural': 'eventos',
                'ordering': ['fecha', 'id'],
            },
        ),
        migrations.CreateModel(
            name='VersionDiseno',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('numero', models.PositiveSmallIntegerField(verbose_name='versión')),
                ('archivo', models.FileField(upload_to=produccion.models.ruta_diseno)),
                ('nombre_original', models.CharField(max_length=255)),
                ('sha256', models.CharField(max_length=64, verbose_name='SHA-256')),
                ('estado', models.CharField(choices=[('esperando', 'Esperando al cliente'), ('aceptada', 'Aceptada por el cliente'), ('rechazada', 'Rechazada')], default='esperando', max_length=12)),
                ('comentario', models.TextField(blank=True)),
                ('subida_en', models.DateTimeField(auto_now_add=True)),
                ('orden', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='disenos', to='produccion.orden')),
                ('subida_por', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'versión de diseño',
                'verbose_name_plural': 'versiones de diseño',
                'ordering': ['orden', 'numero'],
            },
        ),
        migrations.AddIndex(
            model_name='orden',
            index=models.Index(fields=['estado', 'etapa_actual'], name='orden_estado_etapa_idx'),
        ),
        migrations.AddConstraint(
            model_name='orden',
            constraint=models.CheckConstraint(condition=models.Q(('cantidad__gt', 0)), name='orden_cantidad_positiva'),
        ),
        migrations.AddConstraint(
            model_name='orden',
            constraint=models.CheckConstraint(condition=models.Q(('estado__in', ['esperando_diseno', 'en_produccion', 'terminada'])), name='orden_estado_valido'),
        ),
        migrations.AddConstraint(
            model_name='orden',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('estado', 'en_produccion'), ('etapa_actual__isnull', False)), models.Q(models.Q(('estado', 'en_produccion'), _negated=True), ('etapa_actual__isnull', True)), _connector='OR'), name='orden_etapa_segun_estado'),
        ),
        migrations.AddConstraint(
            model_name='etapa',
            constraint=models.UniqueConstraint(fields=('tipo', 'secuencia'), name='etapa_secuencia_unica'),
        ),
        migrations.AddConstraint(
            model_name='versiondiseno',
            constraint=models.UniqueConstraint(fields=('orden', 'numero'), name='diseno_version_unica'),
        ),
        migrations.AddConstraint(
            model_name='versiondiseno',
            constraint=models.UniqueConstraint(condition=models.Q(('estado__in', ['esperando', 'aceptada'])), fields=('orden',), name='diseno_una_version_abierta'),
        ),
    ]
