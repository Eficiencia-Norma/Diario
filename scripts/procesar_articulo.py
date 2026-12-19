import json
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urlparse
import requests

ISSUE_NUMBER = int(os.environ["ISSUE_NUMBER"])
ISSUE_BODY = os.environ.get("ISSUE_BODY", "")

IMG_DIR = "img/articulos"
ADJ_DIR = "adjuntos"
JSON_PATH = "articulos.json"
MAX_BYTES = 20 * 1024 * 1024  # Límite de 20 MB por archivo

EXT_IMAGENES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
EXT_BLOQUEADAS = {".exe", ".bat", ".cmd", ".sh", ".ps1", ".msi", ".js", ".vbs"}

os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(ADJ_DIR, exist_ok=True)


def extraer_campo(titulo):
    patron = rf"### {re.escape(titulo)}\s*\n+([\s\S]*?)(?=\n### |\Z)"
    m = re.search(patron, ISSUE_BODY)
    if not m:
        return ""
    val = m.group(1).strip()
    return "" if val == "_No response_" else val


def extraer_urls(texto):
    urls = []
    # Enlaces Markdown [nombre](url) o ![alt](url)
    for m in re.findall(r"!\\[[^\\]]*\]\\((https?://[^\s)]+)\\)|\\[[^\\]]*\]\\((https?://[^\s)]+)\\)", texto):
        u = m or m[1]
        if u not in urls:
            urls.append(u)
    # URLs sueltas (incluyendo user-attachments de GitHub)
    for u in re.findall(r"(?<!\\()(https?://[^\s<>)\"']+)", texto):
        if u not in urls:
            urls.append(u)
    return urls


def limpiar_nombre(nombre):
    return re.sub(r"[^a-zA-Z0-9._-]", "_", nombre)[:80]


def descargar_archivo(url, indice):
    headers = {"User-Agent": "EficienciaNorma-Bot/1.0"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "github.com" in url:
        headers["Authorization"] = f"Bearer {token}"

    resp = requests.get(url, headers=headers, timeout=30, stream=True)
    resp.raise_for_status()

    # Detectar nombre y extensión desde cabecera o URL
    cd = resp.headers.get("content-disposition", "")
    m_fn = re.search(r'filename="?([^";]+)"?', cd)
    nombre = m_fn.group(1) if m_fn else os.path.basename(urlparse(url).path)
    if not nombre or "." not in nombre:
        ct = resp.headers.get("content-type", "").split(";").strip()
        ext_map = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/webp": ".webp",
            "image/gif": ".gif",
            "application/pdf": ".pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
            "text/plain": ".txt",
            "text/markdown": ".md",
        }
        nombre = f"archivo_{indice}{ext_map.get(ct, '.bin')}"

    nombre = limpiar_nombre(nombre)
    ext = os.path.splitext(nombre)[1].lower()
    if ext in EXT_BLOQUEADAS:
        return None, None

    contenido = bytearray()
    for chunk in resp.iter_content(chunk_size=65536):
        contenido.extend(chunk)
        if len(contenido) > MAX_BYTES:
            raise ValueError(f"Archivo {nombre} supera el límite de 20 MB.")

    return nombre, bytes(contenido)


def procesar_docx(ruta_archivo, issue_id, imagenes_out):
    from docx import Document

    doc = Document(ruta_archivo)
    bloques = []
    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        estilo = (p.style.name or "").lower()
        if "heading 1" in estilo or "título 1" in estilo:
            bloques.append(f"## {txt}")
        elif "heading 2" in estilo or "heading 3" in estilo or "título" in estilo:
            bloques.append(f"### {txt}")
        else:
            bloques.append(txt)

    # Extraer imágenes incrustadas en el .docx
    with zipfile.ZipFile(ruta_archivo, "r") as z:
        for i, item in enumerate(z.namelist(), start=1):
            if item.startswith("word/media/"):
                ext = os.path.splitext(item)[1].lower()
                if ext in EXT_IMAGENES:
                    dest = f"{IMG_DIR}/{issue_id}_docx_{i}{ext}"
                    with open(dest, "wb") as f:
                        f.write(z.read(item))
                    imagenes_out.append(dest)

    return "\n\n".join(bloques)


def procesar_pdf(ruta_archivo, issue_id, imagenes_out):
    import fitz  # PyMuPDF

    doc = fitz.open(ruta_archivo)
    paginas = []
    img_idx = 0
    for page in doc:
        txt = page.get_text("text").strip()
        if txt:
            paginas.append(txt)
        for img in page.get_images(full=True):
            xref = img
            base = doc.extract_image(xref)
            ext = "." + base["ext"].lower()
            if ext in EXT_IMAGENES:
                img_idx += 1
                dest = f"{IMG_DIR}/{issue_id}_pdf_{img_idx}{ext}"
                with open(dest, "wb") as f:
                    f.write(base["image"])
                imagenes_out.append(dest)

    return "\n\n".join(paginas)


def procesar_pptx(ruta_archivo, issue_id, imagenes_out):
    from pptx import Presentation

    prs = Presentation(ruta_archivo)
    bloques = []
    img_idx = 0
    for idx, slide in enumerate(prs.slides, start=1):
        textos = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = shape.text_frame.text.strip()
                if t:
                    textos.append(t)
            if shape.shape_type == 13:  # PICTURE
                img_idx += 1
                ext = "." + shape.image.ext.lower()
                if ext in EXT_IMAGENES:
                    dest = f"{IMG_DIR}/{issue_id}_pptx_{img_idx}{ext}"
                    with open(dest, "wb") as f:
                        f.write(shape.image.blob)
                    imagenes_out.append(dest)
        if textos:
            bloques.append(f"### Diapositiva {idx}\n\n" + "\n\n".join(textos))
    return "\n\n".join(bloques)


def procesar_odt(ruta_archivo, issue_id, imagenes_out):
    bloques = []
    with zipfile.ZipFile(ruta_archivo, "r") as z:
        if "content.xml" in z.namelist():
            root = ET.fromstring(z.read("content.xml"))
            for elem in root.iter():
                if elem.tag.endswith("}p") or elem.tag.endswith("}h"):
                    txt = "".join(elem.itertext()).strip()
                    if txt:
                        bloques.append(f"## {txt}" if elem.tag.endswith("}h") else txt)
        for i, item in enumerate(z.namelist(), start=1):
            if item.startswith("Pictures/"):
                ext = os.path.splitext(item)[1].lower()
                if ext in EXT_IMAGENES:
                    dest = f"{IMG_DIR}/{issue_id}_odt_{i}{ext}"
                    with open(dest, "wb") as f:
                        f.write(z.read(item))
                    imagenes_out.append(dest)
    return "\n\n".join(bloques)


def main():
    seccion = extraer_campo("Sección del Diario")
    materia = extraer_campo("Materia")
    titulo = extraer_campo("Título del Artículo")
    bajada = extraer_campo("Bajada o Resumen Corto")
    autor = extraer_campo("Autor")
    cuerpo = extraer_campo("Cuerpo del Artículo")
    adjuntos_raw = extraer_campo("Imágenes o archivos adjuntos")

    urls = extraer_urls(adjuntos_raw + "\n" + cuerpo)
    imagenes = []
    descargas = []
    textos_extraidos = []

    for i, url in enumerate(urls, start=1):
        try:
            nombre, data = descargar_archivo(url, i)
            if not nombre:
                continue
            ext = os.path.splitext(nombre)[1].lower()

            if ext in EXT_IMAGENES:
                ruta = f"{IMG_DIR}/{ISSUE_NUMBER}_{i}_{nombre}"
                with open(ruta, "wb") as f:
                    f.write(data)
                imagenes.append(ruta)
            else:
                ruta = f"{ADJ_DIR}/{ISSUE_NUMBER}_{nombre}"
                with open(ruta, "wb") as f:
                    f.write(data)
                descargas.append({"nombre": nombre, "ruta": ruta, "tipo": ext.lstrip(".").upper()})

                if ext == ".docx":
                    textos_extraidos.append(procesar_docx(ruta, ISSUE_NUMBER, imagenes))
                elif ext == ".pdf":
                    textos_extraidos.append(procesar_pdf(ruta, ISSUE_NUMBER, imagenes))
                elif ext == ".pptx":
                    textos_extraidos.append(procesar_pptx(ruta, ISSUE_NUMBER, imagenes))
                elif ext == ".odt":
                    textos_extraidos.append(procesar_odt(ruta, ISSUE_NUMBER, imagenes))
                elif ext in {".txt", ".md"}:
                    textos_extraidos.append(data.decode("utf-8", errors="replace").strip())
                elif ext in {".html", ".htm"}:
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(data.decode("utf-8", errors="replace"), "html.parser")
                    textos_extraidos.append(soup.get_text("\n\n", strip=True))
        except Exception as e:
            print(f"Aviso procesando {url}: {e}")

    # Si el cuerpo venía vacío o solo con enlaces, usar el texto extraído del documento
    cuerpo_limpio = re.sub(r"!\[[^\]]*\]\([^)]+\\)|https?://\S+", "", cuerpo).strip()
    if len(cuerpo_limpio) < 40 and textos_extraidos:
        cuerpo_final = "\n\n".join(t for t in textos_extraidos if t)
    else:
        cuerpo_final = cuerpo

    # Guardar en articulos.json (reemplaza si el Issue ya existía)
    if os.path.exists(JSON_PATH):
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            articulos = json.load(f)
    else:
        articulos = []

    articulos = [a for a in articulos if a.get("id") != ISSUE_NUMBER]
    nuevo = {
        "id": ISSUE_NUMBER,
        "fecha": datetime.utcnow().strftime("%Y-%m-%d"),
        "seccion": seccion,
        "materia": materia,
        "titulo": titulo,
        "bajada": bajada,
        "autor": autor,
        "cuerpo": cuerpo_final,
        "imagen_portada": imagenes if imagenes else "",
        "imagenes": imagenes,
        "descargas": descargas,
    }
    articulos.insert(0, nuevo)

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(articulos, f, ensure_ascii=False, indent=2)

    print(f"Publicado #{ISSUE_NUMBER}: {len(imagenes)} imágenes, {len(descargas)} archivos.")


if __name__ == "__main__":
    main()
