from django.db.models import Count

from produccion.models import Evento

avances = Evento.objects.filter(accion__in=[Evento.Accion.AVANZADA, Evento.Accion.TERMINADA])
repetidos = avances.values("orden", "etapa_origen").annotate(veces=Count("id")).filter(veces__gt=1)
print("Avances registrados:", avances.count())
print("Etapas registradas más de una vez:", repetidos.count())
