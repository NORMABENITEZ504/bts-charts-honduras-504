"""Descarga las listas de kworb.net (Honduras), filtra BTS y sus integrantes
(solistas y colaboraciones, aunque no sean el artista principal) y guarda data.json."""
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


def ids_de_celda(cell):
    return {m.group(1) for a in cell.find_all("a")
            for m in [re.search(r"/artist/([A-Za-z0-9]+)", a.get("href", ""))] if m}


def nombres_de_celda(cell):
    """Nombres (normalizados) del artista principal y de TODOS los colaboradores."""
    nombres = set()
    for a in cell.find_all("a"):
        if "artist" in a.get("href", ""):
            nombres.add(norm(a.get_text()))
    texto = re.sub(r"\s+", " ", cell.get_text())
    cabeza, _, cola = texto.partition(" - ")
    for p in re.split(r",|&| x | feat\.? | ft\.? | w/ | with ", cabeza, flags=re.I):
        nombres.add(norm(p))
    # colaboradores entre paréntesis o corchetes: (feat. X), [with X], (w/ X)
    for m in re.finditer(r"[\(\[]\s*(?:w/|feat\.?|ft\.?|featuring|with|con)\s+([^)\]]*)[\)\]]", cola, flags=re.I):
        for p in re.split(r",|&| y | and ", m.group(1)):
            nombres.add(norm(p))
    # colaboradores sin paréntesis: "Título ft. X & Y"
    for m in re.finditer(r"(?:^|\s)(?:w/|feat\.?|ft\.?|featuring)\s+([^()\[\]]+)", cola, flags=re.I):
        for p in re.split(r",|&| y | and ", m.group(1)):
            nombres.add(norm(p))
    return nombres


def num(t):
    t = re.sub(r"[^\d]", "", t or "")
    return int(t) if t else None


def mapa_columnas(tr):
    """Posición de cada columna de Spotify leyendo los encabezados de la tabla."""
    tabla = tr.find_parent("table")
    cab = tabla.find("tr") if tabla else None
    celdas = cab.find_all(["th", "td"]) if cab else []
    m = {}
    for i, c in enumerate(celdas):
        t = c.get_text(strip=True).lower()
        if t == "days": m["dias"] = i
        elif t == "streams": m["streams"] = i
        elif t == "streams+": m["dif"] = i
        elif t == "total": m["total"] = i
    return m


def leer_lista(html, nombres_ok, excluir, base="https://kworb.net/", ids_ok=None, spotify=False):
    soup = BeautifulSoup(html, "html.parser")
    m = re.search(r"\d{4}/\d{2}/\d{2}", soup.get_text(" "))
    fecha = m.group(0) if m else None
    filas = []
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) < 2 or not tds[0].get_text(strip=True).isdigit():
            continue
        celda = next((td for td in tds[1:] if " - " in td.get_text() and td.find("a")), None) \
            or next((td for td in tds[1:] if " - " in td.get_text()), None)
        if celda is None:
            continue
        idx = tds.index(celda)
        texto = re.sub(r"\s+", " ", celda.get_text()).strip()
        coincide = bool(nombres_de_celda(celda) & nombres_ok)
        if ids_ok:
            coincide = coincide or bool(ids_de_celda(celda) & ids_ok)
        if not coincide:
            continue
        if any(x and x in norm(texto) for x in excluir):
            continue
        enlace = next((a.get("href") for a in celda.find_all("a") if "track" in a.get("href", "")), None) \
            or next((a.get("href") for a in celda.find_all("a")), None)
        fila = {
            "pos": int(tds[0].get_text(strip=True)),
            "cambio": tds[1].get_text(strip=True) if idx > 1 else "",
            "texto": texto,
            "url": urljoin(base, enlace) if enlace else None,
        }
        if spotify:
            cols = mapa_columnas(tr)
            def celda_n(clave, defecto):
                i = cols.get(clave, defecto)
                return tds[i].get_text(" ", strip=True) if i < len(tds) else ""
            fila["dias"] = num(celda_n("dias", 3))
            fila["streams"] = num(celda_n("streams", 6))
            fila["dif_streams"] = celda_n("dif", 7)
            fila["total"] = num(celda_n("total", 10))
        filas.append(fila)
    return fecha, filas


def main():
    cfg = json.load(open(os.path.join(AQUI, "config.json"), encoding="utf-8"))
    ruta = os.path.join(AQUI, "data.json")
    previo = {}
    if os.path.exists(ruta):
        previo = json.load(open(ruta, encoding="utf-8")).get("fuentes", {})
    nombres_ok = {norm(n) for n in cfg["artistas"]}
    ids_ok = set(cfg.get("spotify_ids", {}).values())
    excluir = [norm(x) for x in cfg.get("excluir", [])]
    salida = {}
    for f in cfg["fuentes"]:
        if not f.get("url"):
            continue
        es_spotify = f.get("tipo") == "spotify"
        try:
            fecha, filas = leer_lista(descargar(f["url"]), nombres_ok, excluir,
                                      ids_ok=ids_ok if es_spotify else None, spotify=es_spotify)
            salida[f["id"]] = {"nombre": f["nombre"], "tipo": f.get("tipo", ""), "url": f["url"],
                               "fecha_lista": fecha, "filas": filas, "error": None}
            print(f"{f['nombre']}: {len(filas)} canciones de BTS")
        except Exception as e:  # si falla, se conserva la lista anterior
            viejo = previo.get(f["id"], {"filas": [], "fecha_lista": None})
            salida[f["id"]] = {"nombre": f["nombre"], "tipo": f.get("tipo", ""), "url": f["url"],
                               "fecha_lista": viejo.get("fecha_lista"),
                               "filas": viejo.get("filas", []), "error": str(e)[:120]}
            print(f"{f['nombre']}: ERROR {e}", file=sys.stderr)
    data = {"generado": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "fuentes": salida}
    json.dump(data, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
