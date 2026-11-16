"""Datos ficticios de demostración. Las rutas por tipo de trabajo son un supuesto (S4).

Uso: python manage.py seed_demo   (idempotente; contraseña de usuarios = DEMO_PASSWORD de .env)
"""
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.models import Area, EtapaPlantilla, Orden, TipoTrabajo

# Kotoduo tiene dos áreas de producción (R-05). Diseño no es un área: el diseño se
# acepta antes de que la orden pase a producción.
AREAS = ["Producción", "Sublimación"]

# Etapas por tipo de trabajo: supuesto por validar con Kotoduo (S4).
RUTAS = {
    "Prenda bordada": [("Corte y confección", "Producción"), ("Bordado", "Producción"),
                       ("Control de calidad y embalaje", "Producción")],
    "Prenda sublimada": [("Impresión y planchado", "Sublimación"), ("Corte y costura", "Producción"),
                         ("Control de calidad y embalaje", "Producción")],
    "Letrero": [("Impresión gran formato", "Producción"), ("Montaje", "Producción"),
                ("Instalación en terreno", "Producción")],
    "Souvenir grabado": [("Grabado", "Producción"), ("Control y embalaje", "Producción")],
}

DISENO_DEMO = Path(__file__).with_name("diseno_demo.png")

# usuario, nombre, rol, área
USUARIOS = [
    ("admin", "Administración", Rol.ADMIN, None),
    ("lider", "Líder de producción", Rol.LIDER, None),
    ("ventas", "Vendedor demo", Rol.VENTAS, None),
    ("diseno", "Diseñador demo", Rol.DISENO, None),
    ("op_produccion", "Operario producción", Rol.OPERARIO, "Producción"),
    ("op_sublimacion", "Operario sublimación", Rol.OPERARIO, "Sublimación"),
]

class Command(BaseCommand):
    help = "Carga áreas, tipos de trabajo con etapas, un usuario por rol y órdenes ficticias."

    @transaction.atomic
    def handle(self, *args, **opts):
        clave = self._clave_env()
        areas = {}
        for i, nombre in enumerate(AREAS, 1):
            areas[nombre], _ = Area.objects.get_or_create(nombre=nombre, defaults={"orden": i})
        tipos = {}
        for nombre, etapas in RUTAS.items():
            tipos[nombre], _ = TipoTrabajo.objects.get_or_create(nombre=nombre)
            for sec, (etapa, area) in enumerate(etapas, 1):
                EtapaPlantilla.objects.get_or_create(
                    tipo=tipos[nombre], secuencia=sec, defaults={"nombre": etapa, "area": areas[area]})
        usuarios = {}
        for username, nombre, rol, area in USUARIOS:
            u = Usuario.objects.filter(username=username).first()
            if u is None:
                u = Usuario(username=username, first_name=nombre, rol=rol, area=areas.get(area))
                u.set_password(clave)
                u.full_clean()
                u.save()
            usuarios[username] = u
        if not Orden.objects.exists():
            self._ordenes(tipos, usuarios)
        self.stdout.write(self.style.SUCCESS(
            f"Listo: {Area.objects.count()} áreas, {TipoTrabajo.objects.count()} tipos, "
            f"{Usuario.objects.count()} usuarios, {Orden.objects.count()} órdenes."))

    def _clave_env(self):
        import environ
        env = environ.Env()
        environ.Env.read_env(settings.BASE_DIR / ".env")
        clave = env("DEMO_PASSWORD", default=None)
        if not clave:
            raise CommandError("Defina DEMO_PASSWORD en app/.env")
        return clave

    def _ordenes(self, tipos, u):
        hoy = timezone.localdate()

        def nueva(tipo, producto, cantidad, tecnica, dias, ficha):
            return services.crear_orden(u["ventas"], {
                "tipo": tipos[tipo], "producto": producto, "cantidad": cantidad, "tecnica": tecnica,
                "materiales": "Según ficha", "fecha_entrega": hoy + timedelta(days=dias), "ficha": ficha})

        o1 = nueva("Prenda bordada", "Polerón institucional colegio", 50, "Bordado", 10,
                   {"Tallas": "S 10, M 20, L 15, XL 5", "Color": "Azul marino", "Ubicación": "Pecho izquierdo"})
        o2 = nueva("Prenda sublimada", "Camiseta club deportivo", 30, "Sublimación", 7,
                   {"Tallas": "M 15, L 15", "Colores": "Rojo y blanco"})
        o3 = nueva("Letrero", "Letrero fachada 3x1 m", 1, "Impresión gran formato", 5,
                   {"Medidas": "300 x 100 cm", "Soporte": "PVC 5 mm"})
        nueva("Souvenir grabado", "Llaveros grabados aniversario", 200, "Grabado láser", 14,
              {"Material": "Madera", "Texto": "25 años"})  # sin diseño: Diseño la ve "por subir"
        o5 = nueva("Letrero", "Pendón roller 2 m", 2, "Impresión gran formato", 9,
                   {"Medidas": "85 x 200 cm", "Soporte": "Tela PVC"})
        lider, ventas = u["lider"], u["ventas"]

        def diseno(o, aceptar):
            with DISENO_DEMO.open("rb") as f:
                services.subir_diseno(o, u["diseno"], File(f, name="diseno_demo.png"))
            if aceptar:  # Ventas registra que el cliente aceptó: pasa sola a producción (R-05)
                services.respuesta_cliente(o, ventas, True, "Aceptado por el cliente (demo)")

        diseno(o5, aceptar=False)  # espera la respuesta del cliente
        for o in (o1, o2, o3):
            diseno(o, aceptar=True)
        # o1: la líder asigna Corte y confección; el operario la termina y se le asigna Bordado.
        o1.refresh_from_db()
        services.asignar(o1, lider, u["op_produccion"].pk)
        services.avanzar(o1, u["op_produccion"], o1.etapa_actual_id)
        o1.refresh_from_db()
        services.asignar(o1, lider, u["op_produccion"].pk)
        # o2: asignada en Sublimación. o3 queda en producción sin asignar: la líder la ve en su bandeja.
        o2.refresh_from_db()
        services.asignar(o2, lider, u["op_sublimacion"].pk)
