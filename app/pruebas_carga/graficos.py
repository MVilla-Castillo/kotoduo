import csv
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt

plt.switch_backend("Agg")

AZUL = "#257de0"
TEXTO = "#191919"
SECUNDARIO = "#666666"
GUIA = "#9a9a9a"

plt.rcParams.update({
    "font.family": ["Calibri", "DejaVu Sans"],
    "font.size": 12,
    "axes.edgecolor": "#cccccc",
    "axes.labelcolor": SECUNDARIO,
    "axes.titlecolor": TEXTO,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#ececec",
    "xtick.color": SECUNDARIO,
    "ytick.color": SECUNDARIO,
})


def leer(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def percentil(valores, p):
    ordenados = sorted(valores)
    return ordenados[max(0, math.ceil(p / 100 * len(ordenados)) - 1)]


def subtitulo(eje, texto):
    eje.text(0, 1.02, texto, transform=eje.transAxes, color=SECUNDARIO, fontsize=11, va="bottom")


def guardar(figura, salida, nombre):
    figura.tight_layout()
    figura.savefig(salida / nombre, dpi=300)
    plt.close(figura)


def grafico_estres(registro, salida):
    filas = leer(registro)
    tiempos = {}
    for fila in filas:
        if fila["nombre"] == "tablero":
            tramo = (int(fila["usuarios"]) + 9) // 10 * 10
            tiempos.setdefault(tramo, []).append(int(fila["ms"]) / 1000)
    usuarios = [tramo for tramo in sorted(tiempos) if len(tiempos[tramo]) >= 20]
    p95 = [percentil(tiempos[tramo], 95) for tramo in usuarios]
    errores = sum(fila["ok"] != "True" for fila in filas)
    figura, eje = plt.subplots(figsize=(8, 4.5))
    eje.plot(usuarios, p95, color=AZUL, linewidth=2, marker="o", markersize=8)
    eje.axhline(2, color=GUIA, linestyle="--", linewidth=1.5)
    eje.text(usuarios[0], 2.05, "Límite RNF03: 2 s", color=SECUNDARIO, va="bottom")
    eje.annotate(f"{p95[-1]:.2f} s", (usuarios[-1], p95[-1]), textcoords="offset points", xytext=(0, 10),
                 ha="center", color=TEXTO, fontweight="bold")
    eje.set_ylim(0, max(2.4, max(p95) * 1.15))
    eje.set_xlabel("Usuarios simultáneos")
    eje.set_ylabel("Segundos (percentil 95)")
    eje.set_title("Respuesta del tablero en EC2 según los usuarios", pad=28)
    subtitulo(eje, f"{len(filas):,} peticiones · {errores} errores".replace(",", "."))
    guardar(figura, salida, "grafico2_estres.png")


def segundos_desde_inicio(horas):
    segundos = []
    for hora in horas:
        h, m, s = (int(parte) for parte in hora.split(":"))
        actual = h * 3600 + m * 60 + s
        if segundos and actual < segundos[-1] - 43200:
            actual += 86400
        segundos.append(actual)
    return [(valor - segundos[0]) / 60 for valor in segundos]


def grafico_recursos(recursos, salida):
    filas = leer(recursos)
    minutos = segundos_desde_inicio([fila["hora"] for fila in filas])
    cpu = [float(fila["cpu_pct"]) for fila in filas]
    ram = [int(fila["ram_usada_mib"]) for fila in filas]
    total = int(filas[0]["ram_total_mib"])
    figura, (eje_cpu, eje_ram) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True)
    eje_cpu.plot(minutos, cpu, color=AZUL, linewidth=1.8)
    eje_cpu.set_ylim(0, 100)
    eje_cpu.set_ylabel("CPU (%)")
    eje_cpu.set_title("Instancia t3.small durante la carga", pad=28)
    subtitulo(eje_cpu, f"CPU promedio {sum(cpu) / len(cpu):.0f} % · máximo {max(cpu):.0f} %")
    eje_ram.plot(minutos, ram, color=AZUL, linewidth=1.8)
    eje_ram.axhline(total, color=GUIA, linestyle="--", linewidth=1.5)
    eje_ram.text(minutos[0], total * 0.97, f"Memoria total: {total} MiB", color=SECUNDARIO, va="top")
    eje_ram.set_ylim(0, total * 1.08)
    eje_ram.set_ylabel("RAM usada (MiB)")
    eje_ram.set_xlabel("Minutos de prueba")
    eje_ram.annotate(f"máximo {max(ram)} MiB", (minutos[ram.index(max(ram))], max(ram)), textcoords="offset points",
                     xytext=(0, 8), ha="center", color=TEXTO, fontweight="bold")
    guardar(figura, salida, "grafico3_recursos.png")


def grafico_visibilidad(registro, salida, duplicados):
    tiempos = sorted(int(fila["ms"]) / 1000 for fila in leer(registro) if fila["nombre"] == "avance_en_tablero")
    if not tiempos:
        sys.exit("carga.csv no tiene avances medidos: revise que Locust pudo iniciar sesión.")
    porcentaje = [(indice + 1) / len(tiempos) * 100 for indice in range(len(tiempos))]
    figura, eje = plt.subplots(figsize=(8, 4.5))
    eje.step(tiempos, porcentaje, where="post", color=AZUL, linewidth=2.2)
    eje.axvline(5, color=GUIA, linestyle="--", linewidth=1.5)
    eje.text(5.08, 6, "Refresco del\ntablero: 5 s", color=SECUNDARIO, va="bottom")
    mediana = percentil(tiempos, 50)
    eje.plot([mediana], [50], marker="o", color=AZUL, markersize=8)
    eje.annotate(f"La mitad, en {mediana:.1f} s", (mediana, 50), textcoords="offset points", xytext=(10, -4),
                 color=TEXTO, fontweight="bold", va="top")
    eje.set_xlim(0, max(6, tiempos[-1] + 0.5))
    eje.set_ylim(0, 104)
    eje.set_xlabel("Segundos desde que el operario confirma")
    eje.set_ylabel("Avances visibles para la líder (%)")
    eje.set_title("Del celular del operario al tablero de la líder", pad=28)
    texto = f"{len(tiempos)} avances medidos en EC2 con 20 usuarios · p95 {percentil(tiempos, 95):.1f} s"
    if duplicados is not None:
        texto += f" · {duplicados} avances duplicados"
    subtitulo(eje, texto)
    guardar(figura, salida, "grafico1_avances.png")


def main():
    registro_estres, recursos, registro_carga, salida = sys.argv[1:5]
    duplicados = sys.argv[5] if len(sys.argv) > 5 else None
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    grafico_estres(registro_estres, salida)
    grafico_recursos(recursos, salida)
    grafico_visibilidad(registro_carga, salida, duplicados)


main()
