"""BTS Charts Honduras - versión Streamlit.
Lee las listas de kworb.net cuando alguien abre la página y guarda el resultado
4 horas (así no se vuelve a descargar en cada visita)."""
import json, os
from datetime import datetime, timezone, timedelta

import pandas as pd
import streamlit as st

import update_charts as uc

AQUI = os.path.dirname(os.path.abspath(__file__))
HONDURAS = timezone(timedelta(hours=-6))  # Honduras no usa horario de verano

st.set_page_config(page_title="BTS Charts Honduras", page_icon="💜", layout="wide")


def leer_json(nombre, defecto):
    try:
        with open(os.path.join(AQUI, nombre), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto


CFG = leer_json("config.json", {"artistas": [], "fuentes": []})
PERFILES = leer_json("perfiles.json", [])
FUENTES = [f for f in CFG["fuentes"] if f.get("url")]


@st.cache_data(ttl=4 * 3600, show_spinner="Actualizando listas…")
def cargar(url, es_spotify):
    nombres = {uc.norm(n) for n in CFG["artistas"]}
    ids = set(CFG.get("spotify_ids", {}).values())
    excluir = [uc.norm(x) for x in CFG.get("excluir", [])]
    fecha, filas = uc.leer_lista(uc.descargar(url), nombres, excluir,
                                 ids_ok=ids if es_spotify else None, spotify=es_spotify)
    return {"fecha": fecha, "filas": filas,
            "hora": datetime.now(HONDURAS).strftime("%d/%m/%Y %I:%M %p")}


def flecha(c):
    c = c or ""
    if c.startswith("+") and c[1:].isdigit():
        return "▲ " + c[1:]
    if c.startswith("-") and c[1:].isdigit():
        return "▼ " + c[1:]
    if c == "RE":
        return "Reingreso"
    if c in ("NEW", "NE"):
        return "Nueva"
    return "– Igual"


def tabla_spotify(filas):
    df = pd.DataFrame([{
        "Pos.": f["pos"],
        "Cambio": flecha(f["cambio"]),
        "Canción": f["texto"],
        "Streams": f.get("streams"),
        "Vs. día anterior": f.get("dif_streams") or "–",
        "Días en el chart": f.get("dias"),
        "Enlace": f["url"],
    } for f in filas])
    st.dataframe(df, hide_index=True, column_config={
        "Streams": st.column_config.NumberColumn(format="localized"),
        "Días en el chart": st.column_config.NumberColumn(format="localized"),
        "Enlace": st.column_config.LinkColumn("Enlace", display_text="Abrir"),
    })


def tabla_general(filas):
    df = pd.DataFrame([{
        "Pos.": f["pos"], "Cambio": flecha(f["cambio"]),
        "Canción": f["texto"], "Enlace": f["url"],
    } for f in filas])
    st.dataframe(df, hide_index=True, column_config={
        "Enlace": st.column_config.LinkColumn("Enlace", display_text="Abrir"),
    })


st.title("💜 BTS Charts Honduras")

datos, errores = {}, {}
for f in FUENTES:
    try:
        datos[f["id"]] = cargar(f["url"], f.get("tipo") == "spotify")
    except Exception as e:
        errores[f["id"]] = str(e)[:120]

horas = [d["hora"] for d in datos.values()]
if horas:
    st.caption(f"Última actualización: {max(horas)} (hora de Honduras). Se actualiza cada 4 horas.")

pestanas = st.tabs(["Inicio"] + [f["nombre"] for f in FUENTES] + ["Perfiles y redes"])

with pestanas[0]:
    st.subheader("Resumen de hoy")
    st.write("Canciones de BTS y sus integrantes en las listas de Honduras.")
    cols = st.columns(max(len(FUENTES), 1))
    for col, f in zip(cols, FUENTES):
        d = datos.get(f["id"])
        with col:
            if d is None:
                st.metric(f["nombre"], "No disponible")
            elif d["filas"]:
                n = len(d["filas"])
                mejor = min(x["pos"] for x in d["filas"])
                st.metric(f["nombre"], f"{n} canción" if n == 1 else f"{n} canciones",
                          f"Mejor posición: #{mejor}", delta_color="off")
            else:
                st.metric(f["nombre"], "Sin canciones", "Hoy no hay BTS en esta lista", delta_color="off")

for pestana, f in zip(pestanas[1:-1], FUENTES):
    with pestana:
        st.subheader(f"{f['nombre']} Honduras")
        d = datos.get(f["id"])
        if d is None:
            st.warning("No se pudo leer esta lista ahora mismo. Intenta de nuevo en unos minutos.")
            continue
        st.caption(("Lista del " + d["fecha"] + ". " if d["fecha"] else "") + f"Fuente: [kworb.net]({f['url']})")
        if not d["filas"]:
            st.info("No hay canciones de BTS ni de sus integrantes en esta lista.")
        elif f.get("tipo") == "spotify":
            tabla_spotify(d["filas"])
        else:
            tabla_general(d["filas"])

with pestanas[-1]:
    st.subheader("Perfiles y redes")
    st.write("Redes sociales y perfiles de música de BTS y de cada integrante.")
    izq, der = st.columns(2)
    for i, p in enumerate(PERFILES):
        with (izq if i % 2 == 0 else der):
            with st.container(border=True):
                st.markdown(f"**{p['nombre']}**")
                st.markdown("  ·  ".join(f"[{l['red']}]({l['url']})" for l in p["enlaces"]))

st.caption("Página de fans, no oficial. Datos de las listas públicas de kworb.net, "
           "filtrados para BTS y sus integrantes (solistas y colaboraciones).")
