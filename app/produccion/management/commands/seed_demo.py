import os
from datetime import timedelta
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.models import Area, Etapa, Orden, TipoTrabajo

RUTAS = {
    "Prenda bordada": [
        ("Corte y confección", "Producción"),
        ("Bordado", "Producción"),
        ("Control y embalaje", "Producción"),
    ],
    "Prenda sublimada": [
        ("Impresión y planchado", "Sublimación"),
        ("Corte y costura", "Producción"),
        ("Control y embalaje", "Producción"),
    ],
    "Letrero": [
        ("Impresión gran formato", "Producción"),
        ("Montaje", "Producción"),
        ("Instalación en terreno", "Producción"),
    ],
    "Souvenir grabado": [
        ("Grabado", "Producción"),
        ("Control y embalaje", "Producción"),
    ],
}

DATOS_POR_TIPO = {
    "Prenda bordada": ("Bordado", "Tallas\nColor\nUbicación"),
    "Prenda sublimada": ("Sublimación", "Tallas\nColores"),
    "Letrero": ("Impresión gran formato", "Medidas\nSoporte"),
    "Souvenir grabado": ("Grabado láser", "Material\nTexto"),
}

USUARIOS = [
    ("admin", "Andrea Soto", Rol.ADMIN, None),
    ("lider", "Carla Muñoz", Rol.LIDER, None),
    ("ventas", "Pedro Díaz", Rol.VENTAS, None),
    ("diseno", "Sofía Reyes", Rol.DISENO, None),
    ("op_produccion", "Juan Pérez", Rol.OPERARIO, "Producción"),
    ("op_sublimacion", "Diego Torres", Rol.OPERARIO, "Sublimación"),
]

DISENO_DEMO = Path(__file__).with_name("diseno_demo.png")


class Command(BaseCommand):
    help = "Carga áreas, tipos de trabajo, un usuario por rol y órdenes de ejemplo."

    def add_arguments(self, parser):
        parser.add_argument("--carga", type=int, default=0, help="Órdenes extra en producción para pruebas de carga.")

    @transaction.atomic
    def handle(self, *args, **opciones):
        clave = os.environ.get("DEMO_PASSWORD")
        if not clave:
            raise CommandError("Defina DEMO_PASSWORD en app/.env")
        areas = self.crear_areas()
        self.tipos = self.crear_tipos(areas)
        self.usuarios = self.crear_usuarios(areas, clave)
        if not Orden.objects.exists():
            self.crear_ordenes_de_ejemplo()
        for numero in range(1, opciones["carga"] + 1):
            orden = self.nueva_orden("Prenda sublimada", f"Prenda de carga {numero}", 10, "Sublimación", 30, {})
            self.subir_diseno(orden, aceptado=True)
        resumen = f"Listo: {Usuario.objects.count()} usuarios y {Orden.objects.count()} órdenes."
        self.stdout.write(self.style.SUCCESS(resumen))

    def crear_areas(self):
        areas = {}
        for nombre in ["Producción", "Sublimación"]:
            area, creada = Area.objects.get_or_create(nombre=nombre)
            areas[nombre] = area
        return areas

    def crear_tipos(self, areas):
        tipos = {}
        for nombre_tipo, etapas in RUTAS.items():
            tecnica, datos_ficha = DATOS_POR_TIPO[nombre_tipo]
            tipo, creado = TipoTrabajo.objects.get_or_create(
                nombre=nombre_tipo, defaults={"tecnica": tecnica, "datos_ficha": datos_ficha}
            )
            for secuencia, (nombre_etapa, nombre_area) in enumerate(etapas, start=1):
                Etapa.objects.get_or_create(
                    tipo=tipo, secuencia=secuencia, defaults={"nombre": nombre_etapa, "area": areas[nombre_area]}
                )
            tipos[nombre_tipo] = tipo
        return tipos

    def crear_usuarios(self, areas, clave):
        usuarios = {}
        for username, nombre, rol, nombre_area in USUARIOS:
            usuario = Usuario.objects.filter(username=username).first()
            if usuario is None:
                usuario = Usuario(username=username, first_name=nombre, rol=rol, area=areas.get(nombre_area))
                usuario.set_password(clave)
                usuario.save()
            usuarios[username] = usuario
        return usuarios

    def nueva_orden(self, tipo, producto, cantidad, tecnica, dias_para_entregar, ficha):
        return services.crear_orden(self.usuarios["ventas"], {
            "tipo": self.tipos[tipo], "producto": producto, "cantidad": cantidad, "tecnica": tecnica,
            "materiales": "Según ficha", "fecha_entrega": timezone.localdate() + timedelta(days=dias_para_entregar),
            "ficha": ficha,
        })

    def subir_diseno(self, orden, aceptado):
        with DISENO_DEMO.open("rb") as archivo:
            services.subir_diseno(orden, self.usuarios["diseno"], File(archivo, name="diseno_demo.png"))
        if aceptado:
            services.respuesta_cliente(orden, self.usuarios["ventas"], True, "Aceptado por el cliente")
        orden.refresh_from_db()

    def crear_ordenes_de_ejemplo(self):
        polerones = self.nueva_orden(
            "Prenda bordada", "Polerón institucional colegio", 50, "Bordado", 10,
            {"Tallas": "S 10, M 20, L 15, XL 5", "Color": "Azul marino", "Ubicación": "Pecho izquierdo"},
        )
        camisetas = self.nueva_orden(
            "Prenda sublimada", "Camiseta club deportivo", 30, "Sublimación", 7,
            {"Tallas": "M 15, L 15", "Colores": "Rojo y blanco"},
        )
        letrero = self.nueva_orden(
            "Letrero", "Letrero fachada 3x1 m", 1, "Impresión gran formato", 5,
            {"Medidas": "300 x 100 cm", "Soporte": "PVC 5 mm"},
        )
        self.nueva_orden(
            "Souvenir grabado", "Llaveros grabados aniversario", 200, "Grabado láser", 14,
            {"Material": "Madera", "Texto": "25 años"},
        )
        pendon = self.nueva_orden(
            "Letrero", "Pendón roller 2 m", 2, "Impresión gran formato", 9,
            {"Medidas": "85 x 200 cm", "Soporte": "Tela PVC"},
        )
        self.subir_diseno(pendon, aceptado=False)
        for orden in (polerones, camisetas, letrero):
            self.subir_diseno(orden, aceptado=True)
        services.avanzar(polerones, self.usuarios["op_produccion"], polerones.etapa_actual_id)
