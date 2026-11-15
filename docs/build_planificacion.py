"""Genera entrega/Planificacion_Kotoduo.xlsx desde las tablas de docs/informe2/04_1_cronograma.md.

Uso: python docs/build_planificacion.py   (requiere openpyxl)
El estado de cada tarea se mantiene en ESTADO (tablero Kanban).
"""
import re
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parent.parent
MD = (RAIZ / "docs" / "informe2" / "04_1_cronograma.md").read_text(encoding="utf-8")
SALIDA = RAIZ / "entrega" / "Planificacion_Kotoduo.xlsx"

# El Sprint 1 se construyó por adelantado como prototipo: queda "En revisión" hasta la validación T08.
TERMINADO = ["T01", "T02", "T03", "T04", "T05", "T06", "T07"]
EN_REVISION = ["T09", "T10", "T11", "T12", "T13", "T14", "T15", "T17", "T18", "T19", "T23"]  # T17–T19 y T23: adelantos
ESTADO = {t: "Terminado" for t in TERMINADO} | {t: "En revisión" for t in EN_REVISION}
MESES = {"nov": 11, "dic": 12}
AZUL, GRIS = "2F5597", "EEF4FB"


def tabla(titulo):
    """Filas de la primera tabla Markdown que aparece después del título indicado."""
    bloque = MD[MD.index(titulo):]
    lineas = [l for l in bloque.split("\n") if l.startswith("|")]
    inicio = bloque.split("\n").index(lineas[0])
    filas = []
    for l in bloque.split("\n")[inicio:]:
        if not l.startswith("|"):
            break
        filas.append([c.strip() for c in l.strip().strip("|").split("|")])
    return filas[0], [f for f in filas[2:]]


def fechas(texto):
    m = re.fullmatch(r"(\d+)(?: (nov|dic))?(?:–(\d+))? (nov|dic)", re.split(r" \(| · ", texto)[0].strip())
    d1, m1, d2, m2 = m.groups()
    fin = date(2026, MESES[m2], int(d2 or d1))
    ini = date(2026, MESES[m1 or m2], int(d1))
    return ini, fin


def hoja(wb, nombre, cabecera, filas, anchos):
    ws = wb.create_sheet(nombre)
    ws.append(cabecera)
    for f in filas:
        ws.append(f)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=AZUL)
    for fila in ws.iter_rows(min_row=2):
        for c in fila:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, a in enumerate(anchos, 1):
        ws.column_dimensions[get_column_letter(i)].width = a
    ws.freeze_panes = "A2"
    return ws


def main():
    wb = Workbook()
    wb.remove(wb.active)
    limpia = lambda s: s.replace("**", "")

    cab_b, backlog = tabla("product backlog priorizado")
    hoja(wb, "Backlog", cab_b, [[limpia(c) for c in f] for f in backlog], [7, 48, 26, 10, 8, 9])

    cab_t, tareas = tabla("Tareas, dependencias")
    filas = [[limpia(c) for c in f] + [ESTADO.get(f[0], "Por hacer")] for f in tareas]
    hoja(wb, "Tareas", cab_t + ["Estado"], filas, [6, 40, 36, 40, 7, 8, 18, 12])

    s1 = [f for f in filas if "T09" <= f[0] <= "T15"]
    ws = hoja(wb, "Sprint 1", ["Objetivo", "Duración", "Tarea", "Responsable", "Estado"],
              [["Liberar una orden registrada por ventas; cada área ve su tarea actual y la siguiente y la avanza; todo queda registrado",
                "20–27 nov 2026", f"{f[0]} {f[1]}", f[4], f[7]] for f in s1], [40, 15, 45, 12, 12])
    ws.merge_cells(start_row=2, start_column=1, end_row=1 + len(s1), end_column=1)
    ws.merge_cells(start_row=2, start_column=2, end_row=1 + len(s1), end_column=2)

    columnas = ["Por hacer", "En curso", "En revisión", "Terminado"]
    grupos = {c: [f"{f[0]} {f[1]} ({f[4]})" for f in filas if f[7] == c] for c in columnas}
    alto = max(len(v) for v in grupos.values())
    hoja(wb, "Kanban", columnas, [[grupos[c][i] if i < len(grupos[c]) else "" for c in columnas] for i in range(alto)], [42, 30, 42, 42])

    # Cronograma tipo Gantt: una columna por día hábil.
    ws = wb.create_sheet("Cronograma")
    dias, d = [], date(2026, 11, 12)
    while d <= date(2026, 12, 11):
        if d.weekday() < 5:
            dias.append(d)
        d += timedelta(days=1)
    ws.append(["ID", "Tarea", "Resp."] + [x.strftime("%d-%m") for x in dias])
    for f in filas:
        ini, fin = fechas(f[6])
        ws.append([f[0], f[1], f[4]] + ["" for _ in dias])
        for j, x in enumerate(dias):
            if ini <= x <= fin:
                ws.cell(row=ws.max_row, column=4 + j).fill = PatternFill("solid", fgColor=AZUL if "M" in f[4] else "1B7F3B")
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor=GRIS)
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 6, 40
    for j in range(len(dias)):
        ws.column_dimensions[get_column_letter(4 + j)].width = 6
    ws.freeze_panes = "D2"
    ws.cell(row=ws.max_row + 2, column=2, value="Azul = Marcos (incluye M+L) · Verde = Luis. Fechas tentativas.")

    SALIDA.parent.mkdir(exist_ok=True)
    wb.save(SALIDA)
    print(f"Generado {SALIDA.relative_to(RAIZ)}: {len(backlog)} ítems de backlog, {len(filas)} tareas")


if __name__ == "__main__":
    main()
