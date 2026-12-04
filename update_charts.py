"""Descarga las listas de kworb.net (Honduras), filtra BTS y sus integrantes
(solistas y colaboraciones) y guarda el resultado en data.json."""
import json, re, sys, os, datetime, urllib.request
from urllib.parse import urljoin
from bs4 import BeautifulSoup

AQUI = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (compatible; BTS-Charts-Honduras/1.0; pagina de fans)"


def norm(s):
    return re.sub(r"[^a-z0-9\uac00-\ud7a3]", "", s.lower())


def descargar(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def artistas_de_celda(cell):
    """Nombres de artistas (normalizados) de la celda 'Artista - Título (w/ ...)'."""
    nombres = set()
    for a in cell.find_all("a"):
        if "artist" in a.get("href", ""):
            nombres.add(norm(a.get_text()))
    if nombres:
        return nombres
    texto = re.sub(r"\s+", " ", cell.get_text())
    cabeza, _, cola = texto.partition(" - ")
    for p in re.split(r",|&| x | feat\.? | ft\.? | w/ | with ", cabeza, flags=re.I):
        nombres.add(norm(p))
    m = re.search(r"\((?:w/|feat\.?|ft\.?|with)\s+([^)]*)\)", cola, flags=re.I)
    if m:
        for p in re.split(r",|&", m.group(1)):
            nombres.add(norm(p))
    return nombres


def leer_lista(html, nombres_ok, excluir, base="https://kworb.net/"):
    soup = BeautifulSoup(html, "html.parser")
    m = re.search(r"\d{4}/\d{2}/\d{2}", soup.get_text(" "))
    fecha = m.group(0) if m else None
    filas = []
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) < 3 or not tds[0].get_text(strip=True).isdigit():
            continue
        celda = next((td for td in tds[1:] if " - " in td.get_text() and td.find("a")), None) \
            or next((td for td in tds[1:] if " - " in td.get_text()), None)
        if celda is None:
            continue
        texto = re.sub(r"\s+", " ", celda.get_text()).strip()
        if not (artistas_de_celda(celda) & nombres_ok):
            continue
        if any(x and x in norm(texto) for x in excluir):
            continue
        enlace = next((a.get("href") for a in celda.find_all("a") if "track" in a.get("href", "")), None) \
            or next((a.get("href") for a in celda.find_all("a")), None)
        filas.append({
            "pos": int(tds[0].get_text(strip=True)),
            "cambio": tds[1].get_text(strip=True),
            "texto": texto,
            "url": urljoin(base, enlace) if enlace else None,
        })
    return fecha, filas


def main():
    cfg = json.load(open(os.path.join(AQUI, "config.json"), encoding="utf-8"))
    ruta = os.path.join(AQUI, "data.json")
    previo = {}
    if os.path.exists(ruta):
        previo = json.load(open(ruta, encoding="utf-8")).get("fuentes", {})
    nombres_ok = {norm(n) for n in cfg["artistas"]}
    excluir = [norm(x) for x in cfg.get("excluir", [])]
    salida = {}
    for f in cfg["fuentes"]:
        if not f.get("url"):
            continue
        try:
            fecha, filas = leer_lista(descargar(f["url"]), nombres_ok, excluir)
            salida[f["id"]] = {"nombre": f["nombre"], "url": f["url"],
                               "fecha_lista": fecha, "filas": filas, "error": None}
            print(f"{f['nombre']}: {len(filas)} canciones de BTS")
        except Exception as e:  # si falla, se conserva la lista anterior
            viejo = previo.get(f["id"], {"filas": [], "fecha_lista": None})
            salida[f["id"]] = {"nombre": f["nombre"], "url": f["url"],
                               "fecha_lista": viejo.get("fecha_lista"),
                               "filas": viejo.get("filas", []), "error": str(e)[:120]}
            print(f"{f['nombre']}: ERROR {e}", file=sys.stderr)
    data = {"generado": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "fuentes": salida}
    json.dump(data, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
