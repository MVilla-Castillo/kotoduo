"""Genera entrega/Informe2_Kotoduo.docx a partir de docs/informe2/*.md y la plantilla oficial.

Conserva portada, encabezados, pie e índice de la plantilla; el cuerpo lo produce pandoc
con los estilos de la plantilla. Uso (desde la raíz del proyecto):
    uv run --no-project --with pypandoc_binary python docs/build_informe.py
Luego, en Word: actualizar el índice (o ejecutar docs/actualizar_indice.ps1).
"""
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

import pypandoc

RAIZ = Path(__file__).resolve().parent.parent
MD = RAIZ / "docs" / "informe2"
PLANTILLA = RAIZ / "ev.2" / "Material Complementario U2-20261112" / "5. Plantilla Informe 2 Proyecto_Integrado.docx"
SALIDA = RAIZ / "entrega" / "Informe2_Kotoduo.docx"

PORTADA = {
    "NOMBRES:": " Marcos Villa · Luis Jara",
    "CARRERA:": " Analista Programador",
    "ASIGNATURA:": " Proyecto Integrado (TIHV43)",
    "PROYECTO:": " Sistema web de seguimiento de producción para Kotoduo",
    "FECHA:": " 16 de noviembre de 2026",
}
ANCHO_IMG = {  # pulgadas; área útil ≈ 6,5 in
    "gantt": 5.4, "clases": 6.4, "componentes": 3.8, "secuencia_avanzar": 5.4, "despliegue": 4.4,
    "navegacion": 2.8, "cap_movil": 5.0, "cap_tablero_pc": 6.0, "der_conceptual": 3.6, "modelo_logico": 6.4,
}


def anchos_tabla(md):
    """Reescribe la fila separadora de cada tabla con guiones proporcionales al contenido."""
    lineas, out, i = md.split("\n"), [], 0
    while i < len(lineas):
        if (i + 1 < len(lineas) and lineas[i].startswith("|") and re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", lineas[i + 1].strip())):
            j = i + 2
            while j < len(lineas) and lineas[j].startswith("|"):
                j += 1
            filas = [[c.strip() for c in l.strip().strip("|").split("|")] for l in [lineas[i]] + lineas[i + 2:j]]
            n = len(filas[0])
            pesos, minimos = [], []
            for c in range(n):
                celdas = [re.sub(r"[*`]", "", f[c]) for f in filas if c < len(f)]
                promedio = sum(map(len, celdas)) / len(celdas)
                palabra = max((len(w) for x in celdas for w in re.split(r"[\s·/]+", x) if w), default=3)
                pesos.append(min(max(promedio, min(palabra, 22) + 3, 6), 40))
                # Ancho mínimo para que la palabra más larga no se corte (~95 caracteres por fila a 9 pt).
                minimos.append(min(100 * (min(palabra, 14) + 3) / 95, 30))
            pct = [100 * p / sum(pesos) for p in pesos]
            for _ in range(5):
                fijos = [max(p, m) for p, m in zip(pct, minimos)]
                exceso = sum(fijos) - 100
                libres = [i for i, (p, m) in enumerate(zip(fijos, minimos)) if p > m]
                base = sum(fijos[i] - minimos[i] for i in libres) or 1
                pct = [f - (exceso * (f - minimos[i]) / base if i in libres else 0) for i, f in enumerate(fijos)]
            sep = "|" + "|".join("-" * max(3, round(p)) for p in pct) + "|"
            out += [lineas[i], sep] + lineas[i + 2:j]
            i = j
        else:
            out.append(lineas[i])
            i += 1
    return "\n".join(out)


def anchos_imagen(md):
    def ancho(m):
        nombre = Path(m.group(2)).stem
        return f"![{m.group(1)}]({m.group(2)}){{width={ANCHO_IMG.get(nombre, 6.4)}in}}"

    return re.sub(r"!\[([^\]]*)\]\(([^)]+\.png)\)", ancho, md)


ARIAL = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Arial"/>'


def fuente(estilo, tam=None):
    """Fija Arial (y el tamaño en medios puntos) en el rPr de un estilo, respetando el orden del esquema."""
    if "<w:rPr>" not in estilo:
        estilo = estilo.replace("</w:style>", "<w:rPr></w:rPr></w:style>")
    rpr = re.search(r"<w:rPr>.*?</w:rPr>", estilo, re.S).group(0)
    nuevo = re.sub(r"<w:rFonts[^>]*/>", "", rpr).replace("<w:rPr>", "<w:rPr>" + ARIAL, 1)
    if tam:
        if "<w:sz " in nuevo:
            nuevo = re.sub(r'<w:sz w:val="\d+"\s*/>', f'<w:sz w:val="{tam}"/>', nuevo)
            nuevo = re.sub(r'<w:szCs w:val="\d+"\s*/>', f'<w:szCs w:val="{tam}"/>', nuevo)
        else:
            nuevo = nuevo.replace("</w:rPr>", f'<w:sz w:val="{tam}"/><w:szCs w:val="{tam}"/></w:rPr>')
    return estilo.replace(rpr, nuevo)


def formato_arial(estilos):
    """Cuerpo Arial 11 con interlineado 1,5; títulos Arial 12; fuente por defecto Arial."""
    estilos = re.sub(r"(<w:rPrDefault><w:rPr>)<w:rFonts[^>]*/>", lambda m: m.group(1) + ARIAL, estilos)

    def cambiar(sid, f):
        nonlocal estilos
        m = re.search(rf'<w:style [^>]*w:styleId="{sid}".*?</w:style>', estilos, re.S)
        if m:
            estilos = estilos.replace(m.group(0), f(m.group(0)))

    # Normal (portada e índice) queda con su interlineado; el 1,5 va en los estilos del cuerpo (ver `extra`).
    cambiar("Normal", lambda e: fuente(e, 22))
    for sid in ("Ttulo1", "Ttulo2", "Ttulo3"):
        cambiar(sid, lambda e: fuente(e, 24))
    for sid in ("Compact", "ImageCaption"):
        cambiar(sid, fuente)
    return estilos


def listas_fuera_de_tablas(xml):
    """Pandoc usa el estilo Compact en celdas y en listas; las listas del cuerpo pasan a ListaCuerpo (1,5)."""
    partes = re.split(r"(<w:tbl>.*?</w:tbl>)", xml, flags=re.S)
    return "".join(p if p.startswith("<w:tbl>") else re.sub(r'<w:pStyle w:val="Compact"\s*/>', '<w:pStyle w:val="ListaCuerpo"/>', p)
                   for p in partes)


def cuerpo_markdown():
    partes = [p.read_text(encoding="utf-8") for p in sorted(MD.glob("*.md"))]
    return anchos_imagen(anchos_tabla("\n\n".join(partes)))


def main():
    tmp = Path(tempfile.mkdtemp())
    cuerpo = tmp / "cuerpo.docx"
    pypandoc.convert_text(
        cuerpo_markdown(), "docx", format="markdown", outputfile=str(cuerpo),
        extra_args=[f"--reference-doc={PLANTILLA}", f"--resource-path={MD}"],
    )
    zp, zc = zipfile.ZipFile(PLANTILLA), zipfile.ZipFile(cuerpo)
    doc_p = zp.read("word/document.xml").decode("utf-8")
    doc_c = zc.read("word/document.xml").decode("utf-8")

    # 1) Portada e índice de la plantilla: todo lo anterior al primer capítulo, sin la nota de ayuda.
    cuerpo_p = doc_p[doc_p.index("<w:body>") + len("<w:body>"):doc_p.rindex("<w:sectPr")]
    sect_final = doc_p[doc_p.rindex("<w:sectPr"):doc_p.index("</w:body>")]
    parrafos = re.findall(r"<w:p[ >].*?</w:p>|<w:tbl>.*?</w:tbl>|<w:sdt>.*?</w:sdt>", cuerpo_p, flags=re.S)
    texto = lambda x: "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", x))
    inicio = []
    for p in parrafos:
        if "Ttulo1" in p and texto(p).strip().startswith("1. Introducción"):
            break
        if "Tabla dinámica" in texto(p):
            continue
        inicio.append(p)
    def completar(parrafo):
        for etiqueta, valor in PORTADA.items():
            if texto(parrafo).strip().startswith(etiqueta) and texto(parrafo).strip() == etiqueta:
                run = f'<w:r><w:rPr><w:sz w:val="24"/></w:rPr><w:t xml:space="preserve">{valor}</w:t></w:r>'
                return parrafo[: parrafo.rindex("</w:p>")] + run + "</w:p>"
        return parrafo

    inicio = [completar(x) for x in inicio]
    # La portada usa el estilo Título 1 de la plantilla: el índice se limita al marcador "Cuerpo" para no listarla.
    portada = "".join(inicio).replace('TOC \\o "1-3"', 'TOC \\o "1-2" \\b Cuerpo')
    # El título "Tabla de contenidos" de la plantilla viene en 16 pt directo: se lleva a 12 pt como los demás títulos.
    portada = re.sub(r'<w:p[ >](?:(?!</w:p>).)*?Tabla de contenidos.*?</w:p>',
                     lambda m: re.sub(r'<w:sz w:val="\d+"\s*/>', '<w:sz w:val="24"/>', m.group(0)), portada, flags=re.S)

    # 2) Cuerpo de pandoc con relaciones renombradas para no chocar con la plantilla.
    cuerpo_c = doc_c[doc_c.index("<w:body>") + len("<w:body>"):doc_c.rindex("<w:sectPr")]
    cuerpo_c = re.sub(r'r:(embed|id)="(rId\d+)"', r'r:\1="P\2"', cuerpo_c)
    cuerpo_c = listas_fuera_de_tablas(cuerpo_c)
    cuerpo_c = cuerpo_c.replace('<w:tblStyle w:val="Table" />', '<w:tblStyle w:val="Tablaconcuadrcula" />')
    cuerpo_c = cuerpo_c.replace('<w:tblStyle w:val="Table"/>', '<w:tblStyle w:val="Tablaconcuadrcula"/>')
    fin = "".join(inicio[-3:])
    salto = "" if 'w:type="page"' in fin or "<w:sectPr" in fin else '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
    cuerpo_c = '<w:bookmarkStart w:id="90000" w:name="Cuerpo"/>' + cuerpo_c + '<w:bookmarkEnd w:id="90000"/>'
    documento = doc_p[:doc_p.index("<w:body>") + len("<w:body>")] + portada + salto + cuerpo_c + sect_final + "</w:body></w:document>"
    # Declarar espacios de nombres que usa pandoc y la plantilla podría no declarar.
    for ns in re.findall(r'xmlns:\w+="[^"]+"', doc_c[:doc_c.index(">", doc_c.index("<w:document"))]):
        if " " + ns.split("=")[0] + "=" not in documento[:documento.index(">", documento.index("<w:document"))]:
            documento = documento.replace("<w:document ", f"<w:document {ns} ", 1)

    rels_p = zp.read("word/_rels/document.xml.rels").decode("utf-8")
    rels_c = zc.read("word/_rels/document.xml.rels").decode("utf-8")
    nuevas = [re.sub(r'Id="(rId\d+)"', r'Id="P\1"', r) for r in re.findall(r"<Relationship [^>]*/>", rels_c)
              if "/image" in r or "/hyperlink" in r]
    rels = rels_p.replace("</Relationships>", "".join(nuevas) + "</Relationships>")

    estilos = zc.read("word/styles.xml").decode("utf-8")
    # Estilos que pandoc usa y la plantilla no define. Formato pedido: cuerpo Arial 11 con interlineado 1,5,
    # tablas Arial 10 con interlineado simple, títulos Arial 12; figuras y leyendas con interlineado simple.
    extra = {
        "Compact": '<w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr><w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>',
        "ListaCuerpo": '<w:pPr><w:spacing w:before="0" w:after="60" w:line="360" w:lineRule="auto"/></w:pPr>',
        "BodyText": '<w:pPr><w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/></w:pPr>',
        "FirstParagraph": '<w:pPr><w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/></w:pPr>',
        "CaptionedFigure": '<w:pPr><w:keepNext/><w:spacing w:before="120" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>',
        "ImageCaption": '<w:pPr><w:spacing w:after="200" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:rPr><w:i/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>',
    }
    for sid, cuerpo_estilo in extra.items():
        estilos = re.sub(rf'<w:style [^>]*w:styleId="{sid}".*?</w:style>', "", estilos, flags=re.S)
        estilos = estilos.replace("</w:styles>", f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="{sid}"><w:name w:val="{sid}"/><w:basedOn w:val="Normal"/><w:qFormat/>{cuerpo_estilo}</w:style></w:styles>')
    estilos = formato_arial(estilos)
    ajustes = zp.read("word/settings.xml").decode("utf-8")
    if "updateFields" not in ajustes:
        ajustes = ajustes.replace("</w:settings>", '<w:updateFields w:val="true"/></w:settings>')
    tipos = zp.read("[Content_Types].xml").decode("utf-8")
    if 'Extension="png"' not in tipos:
        tipos = tipos.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)

    SALIDA.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:
        for item in zp.infolist():
            if item.is_dir():
                continue
            nombre = item.filename
            datos = {
                "word/document.xml": documento, "word/_rels/document.xml.rels": rels, "word/styles.xml": estilos,
                "word/settings.xml": ajustes, "[Content_Types].xml": tipos,
                "word/numbering.xml": zc.read("word/numbering.xml").decode("utf-8") if "word/numbering.xml" in zc.namelist() else None,
            }.get(nombre)
            z.writestr(nombre, datos.encode("utf-8") if isinstance(datos, str) else zp.read(nombre))
        for nombre in zc.namelist():
            if nombre.startswith("word/media/"):
                z.writestr(nombre.replace("word/media/", "word/media/p_"), zc.read(nombre))
    # Las rutas de imagen de pandoc apuntan a media/<archivo>; se renombran con prefijo p_.
    with zipfile.ZipFile(SALIDA) as z:
        contenido = {n: z.read(n) for n in z.namelist()}
    r = contenido["word/_rels/document.xml.rels"].decode("utf-8")
    r = re.sub(r'(Id="PrId\d+"[^>]*Target=")media/', r"\1media/p_", r)
    contenido["word/_rels/document.xml.rels"] = r.encode("utf-8")
    with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in contenido.items():
            z.writestr(n, d)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Generado {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
