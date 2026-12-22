from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from produccion.models import Evento

desde = timezone.now() - timedelta(minutes=15)
avances = Evento.objects.filter(accion__in=[Evento.Accion.AVANZADA, Evento.Accion.TERMINADA], fecha__gte=desde)
repetidos = avances.values("orden", "etapa_origen").annotate(veces=Count("id")).filter(veces__gt=1)
print("Avances registrados en los últimos 15 minutos:", avances.count())
print("Etapas registradas más de una vez:", repetidos.count())
