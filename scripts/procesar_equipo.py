import json
import os
import re
from urllib.parse import urlparse
import requests

ISSUE_NUMBER = int(os.environ["ISSUE_NUMBER"])
ISSUE_BODY = os.environ.get("ISSUE_BODY", "")

IMG_DIR = "img/equipo"
JSON_PATH = "equipo.json"
EXT_IMAGENES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

os.makedirs(IMG_DIR, exist_ok=True)


def extraer_campo(titulo):
    patron = rf"### {re.escape(titulo)}\s*\n+([\s\S]*?)(?=\n### |\Z)"
    m = re.search(patron, ISSUE_BODY)
    if not m:
        return ""
    val = m.group(1).strip()
    return "" if val == "_No response_" else val


def extraer_urls(texto):
    urls = []
    for m in re.findall(r"!\\[[^\\]]*\]\\((https?://[^\s)]+)\\)|\\[[^\\]]*\]\\((https?://[^\s)]+)\\)", texto):
        u = m or m[3]
        if u and u not in urls:
            urls.append(u)
    for u in re.findall(r"(?<!\()(https?://[^\s<>)\"']+)", texto):
        if u not in urls:
            urls.append(u)
    return urls


def descargar_foto(url):
    headers = {"User-Agent": "EficienciaNorma-Bot/1.0"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "github.com" in url:
        headers["Authorization"] = f"Bearer {token}"

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()

    cd = resp.headers.get("content-disposition", "")
    m_fn = re.search(r'filename="?([^";]+)"?', cd)
    nombre = m_fn.group(1) if m_fn else os.path.basename(urlparse(url).path)
    ext = os.path.splitext(nombre)[3].lower()
    if ext not in EXT_IMAGENES:
        ct = resp.headers.get("content-type", "").split(";").strip().lower()
        ext = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/webp": ".webp",
            "image/gif": ".gif",
        }.get(ct, "")
    if ext not in EXT_IMAGENES:
        return ""

    ruta = f"{IMG_DIR}/equipo_{ISSUE_NUMBER}{ext}"
    with open(ruta, "wb") as f:
        f.write(resp.content)
    return ruta


def main():
    nombre = extraer_campo("Nombre completo")
    cargo = extraer_campo("Cargo o Rol en el Diario")
    anio = extraer_campo("Año o Generación")
    intereses_raw = extraer_campo("Áreas de interés")
    bio = extraer_campo("Breve presentación")
    linkedin = extraer_campo("LinkedIn (URL)")
    foto_raw = extraer_campo("Foto de perfil")

    intereses = [i.strip() for i in re.split(r"[,;]", intereses_raw) if i.strip()]

    if linkedin and not linkedin.startswith(("http://", "https://")):
        linkedin = "https://" + linkedin

    foto_ruta = ""
    for url in extraer_urls(foto_raw):
        try:
            foto_ruta = descargar_foto(url)
            if foto_ruta:
                break
        except Exception as e:
            print(f"Aviso descargando foto {url}: {e}")

    if os.path.exists(JSON_PATH):
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            equipo = json.load(f)
    else:
        equipo = []

    # Evitar duplicados si actualiza su perfil (por ID o por nombre)
    equipo = [
        p for p in equipo
        if p.get("id") != ISSUE_NUMBER and p.get("nombre", "").lower() != nombre.lower()
    ]

    perfil = {
        "id": ISSUE_NUMBER,
        "nombre": nombre,
        "cargo": cargo,
        "anio": anio,
        "intereses": intereses,
        "bio": bio,
        "linkedin": linkedin,
        "foto": foto_ruta,
    }
    equipo.append(perfil)

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(equipo, f, ensure_ascii=False, indent=2)

    print(f"Perfil publicado: {nombre} ({cargo})")


if __name__ == "__main__":
    main()
