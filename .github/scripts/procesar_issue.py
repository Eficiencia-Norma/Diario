import json
import os
import re
from datetime import datetime
from pathlib import Path

SECCIONES_MAP = {
    "Derecho Ambiental": "secciones/derecho-ambiental",
    "Libre Competencia": "secciones/libre-competencia",
    "Derecho del Consumidor": "secciones/derecho-consumo",
    "Banca & Finanzas": "secciones/bancario-financiero",
    "Economia Nacional": "secciones/economia-nacional",
    "Columna de Opinión": "secciones/opinion",
    "Entrevista": "secciones/entrevistas",
}


def extraer_campo(body: str, etiqueta: str) -> str:
    patron = rf"### {re.escape(etiqueta)}\s*\n+(.*?)(?=\n### |\Z)"
    match = re.search(patron, body, re.DOTALL)
    return match.group(1).strip() if match else ""


def slugify(texto: str) -> str:
    texto = re.sub(r"^\\[.*?\\]:\s*", "", texto).lower()
    texto = re.sub(r"[^a-z0-9áéíóúñ]+", "-", texto).strip("-")
    return texto[:60] or "articulo"


def main():
    issue_num = os.environ["ISSUE_NUMBER"]
    raw_title = os.environ["ISSUE_TITLE"]
    body = os.environ.get("ISSUE_BODY", "")

    titulo = re.sub(r"^\\[(Editorial|Mooties)\\]:\s*", "", raw_title).strip()
    fecha = datetime.now().strftime("%Y-%m-%d")
    slug = f"{fecha}-{slugify(titulo)}-{issue_num}"

    # Detectar si es convocatoria de Mooties o artículo editorial
    if "[Mooties]" in raw_title or "Nombre de la competencia" in body:
        carpeta = Path("mooties")
        categoria = "Mooties"
        autor = "Coordinación Mooties"
        bajada = f"Cierre: {extraer_campo(body, 'Fecha límite de postulación')}"
        contenido = extraer_campo(body, "Requisitos, bases y enlace de inscripción")
    else:
        formato = extraer_campo(body, "Tipo de publicación")
        tematica = extraer_campo(body, "Área temática")
        autor = extraer_campo(body, "Autor/a o Equipo") or "Redacción E&N"
        bajada = extraer_campo(body, "Resumen / Bajada (2-3 líneas)")
        contenido = extraer_campo(body, "Borrador o enlaces de referencia")

        if formato in ("Columna de Opinión", "Entrevista"):
            carpeta = Path(SECCIONES_MAP[formato])
            categoria = formato
        else:
            carpeta = Path(SECCIONES_MAP.get(tematica, "secciones/economia-nacional"))
            categoria = tematica or "Actualidad"

    carpeta.mkdir(parents=True, exist_ok=True)
    archivo_md = carpeta / f"{slug}.md"
    archivo_md.write_text(
        f"# {titulo}\n\n**{categoria}** · {fecha} · *{autor}*\n\n> {bajada}\n\n{contenido}\n",
        encoding="utf-8",
    )

    # Actualizar data/noticias.json para la portada
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    json_path = data_dir / "noticias.json"
    noticias = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else []

    noticias.insert(0, {
        "id": issue_num,
        "titulo": titulo,
        "categoria": categoria,
        "autor": autor,
        "fecha": fecha,
        "bajada": bajada,
        "ruta": str(archivo_md),
    })
    json_path.write_text(json.dumps(noticias, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
