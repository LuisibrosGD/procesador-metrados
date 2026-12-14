"""Página web del Procesador de Metrados (Streamlit).

Solo habla con la API por HTTP; no usa el motor directamente.
"""
from __future__ import annotations

import os
import re
import time
from datetime import datetime
from types import SimpleNamespace

import altair as alt
import httpx
import pandas as pd
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000").rstrip("/")
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
NIVELES = ["info", "advertencia", "error"]
NOMBRE_EJEMPLO_A = "Entrega 1 – planos rev. A"
NOMBRE_EJEMPLO_B = "Entrega 2 – planos rev. B"


# ---------- Llamadas a la API ----------

class ErrorApi(Exception):
    """Error devuelto por la API, con mensaje en español para mostrar."""


def _mensaje_error(r: httpx.Response) -> str:
    try:
        return str(r.json()["detalle"])
    except Exception:
        return f"Error {r.status_code} del servidor"


def _llamar(metodo: str, ruta: str, timeout: float = 60, **kwargs) -> httpx.Response:
    try:
        r = httpx.request(metodo, f"{API_URL}{ruta}", timeout=timeout, **kwargs)
    except (httpx.HTTPError, httpx.InvalidURL):
        raise ErrorApi("No se pudo conectar con el servidor. Intente de nuevo en unos segundos.") from None
    if r.status_code >= 400:
        raise ErrorApi(_mensaje_error(r))
    return r


def _json(r: httpx.Response):
    try:
        return r.json()
    except ValueError:
        raise ErrorApi("Respuesta inesperada del servidor") from None


def despertar_servidor(espera_total: float = 90, pausa: float = 3) -> None:
    """Reintenta /salud mientras el servidor gratuito se despierta (502/503 o sin conexión)."""
    limite = time.monotonic() + espera_total
    while True:
        try:
            _llamar("GET", "/salud", timeout=min(30, espera_total))
            return
        except ErrorApi:
            if time.monotonic() + pausa >= limite:
                raise
            time.sleep(pausa)


def api_procesar(archivos, precios, nombre: str, comparar_con: int | None) -> dict:
    files = [("archivos", (a.name, a.getvalue())) for a in archivos]
    if precios is not None:
        files.append(("precios", (precios.name, precios.getvalue())))
    datos = {"nombre": nombre}
    if comparar_con is not None:
        datos["comparar_con"] = str(comparar_con)
    return _json(_llamar("POST", "/procesar", timeout=120, files=files, data=datos))


def api_procesar_ejemplo() -> dict:
    return _json(_llamar("POST", "/procesar-ejemplo", timeout=120))


def api_versiones() -> list[dict]:
    return _json(_llamar("GET", "/versiones"))


def _nombre_descarga(r: httpx.Response, respaldo: str) -> str:
    """Nombre de archivo del encabezado Content-Disposition de la API."""
    m = re.search(r'filename="?([^";]+)"?', r.headers.get("content-disposition", ""))
    return m.group(1) if m else respaldo


@st.cache_data(ttl=600, show_spinner=False)
def api_excel(version_id: int) -> tuple[bytes, str]:
    r = _llamar("GET", f"/versiones/{version_id}/excel", timeout=120)
    return r.content, _nombre_descarga(r, f"resumen_version_{version_id}.xlsx")


@st.cache_data(ttl=600, show_spinner=False)
def api_comparar_xlsx(anterior: int, nueva: int) -> tuple[bytes, str]:
    r = _llamar("GET", "/comparar", timeout=120,
                params={"anterior": anterior, "nueva": nueva, "formato": "xlsx"})
    return r.content, _nombre_descarga(r, f"comparacion_{anterior}_{nueva}.xlsx")


def api_comparar(anterior: int, nueva: int) -> dict:
    return _json(_llamar("GET", "/comparar", params={"anterior": anterior, "nueva": nueva}))


# ---------- Formato ----------

def soles(valor: float | None) -> str:
    return "—" if valor is None or pd.isna(valor) else f"S/ {valor:,.2f}"


def numero(valor: float | None) -> str:
    return "—" if valor is None or pd.isna(valor) else f"{valor:,.2f}"


def signo_soles(valor: float) -> str:
    return f"{'+' if valor >= 0 else '-'}S/ {abs(valor):,.2f}"


def fecha_legible(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")


def escapar_md(texto: str) -> str:
    """Evita que un nombre escrito por el usuario se interprete como Markdown."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|>~$<&:])", r"\\\1", str(texto))


def resumen_comparacion(c: dict) -> str:
    texto = f"Costo directo: {signo_soles(c['diferencia_soles'])}"
    if c["porcentaje"] is not None:
        texto += f" ({c['porcentaje']:+,.2f} %)"
    return f"{texto} respecto a {c['nombre_anterior']}"


# ---------- Tablas ----------

def tabla_presupuesto(partidas: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(partidas, columns=["especialidad", "codigo", "descripcion", "unidad",
                                         "cantidad", "precio_unitario", "parcial"])
    return df.rename(columns={
        "especialidad": "Especialidad", "codigo": "Código", "descripcion": "Descripción",
        "unidad": "Unidad", "cantidad": "Cantidad", "precio_unitario": "P.U. (S/)",
        "parcial": "Parcial (S/)"})


CONFIG_NUMEROS = {
    "Cantidad": st.column_config.NumberColumn(format="%,.2f"),
    "P.U. (S/)": st.column_config.NumberColumn(format="%,.2f"),
    "Parcial (S/)": st.column_config.NumberColumn(format="%,.2f"),
}


def tabla_observaciones(observaciones: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(observaciones, columns=["nivel", "archivo", "ubicacion", "fila",
                                              "codigo", "mensaje"])
    df["fila"] = df["fila"].map(lambda f: "" if pd.isna(f) else str(int(f)))
    df["codigo"] = df["codigo"].fillna("")
    return df.rename(columns={"nivel": "Nivel", "archivo": "Archivo", "ubicacion": "Hoja/Página",
                              "fila": "Fila", "codigo": "Código", "mensaje": "Mensaje"})


def tabla_comparacion(items: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(items, columns=[
        "estado", "especialidad", "codigo", "descripcion", "unidad", "cantidad_anterior",
        "cantidad_nueva", "diferencia", "porcentaje", "diferencia_soles"]).drop(
        columns=["especialidad"])
    df["porcentaje"] = df["porcentaje"].map(lambda p: "" if p is None or pd.isna(p) else f"{p:,.2f}")
    return df.rename(columns={
        "estado": "Estado", "codigo": "Código",
        "descripcion": "Descripción", "unidad": "Unidad",
        "cantidad_anterior": "Cant. anterior", "cantidad_nueva": "Cant. nueva",
        "diferencia": "Diferencia", "porcentaje": "Cambio (%)",
        "diferencia_soles": "Diferencia (S/)"})


# ---------- Vistas ----------

def mostrar_comparacion(c: dict) -> None:
    st.subheader("Comparación con la versión anterior")
    st.info(escapar_md(resumen_comparacion(c)))
    df = tabla_comparacion(c["items"])
    estados = sorted(df["Estado"].unique())
    elegidos = st.multiselect("Estados a mostrar", estados, placeholder="Elija estados",
                              default=[e for e in estados if e != "sin cambio"],
                              key=f"estados_{c['nombre_anterior']}_{len(df)}")
    st.dataframe(df[df["Estado"].isin(elegidos)], hide_index=True, width="stretch",
                 column_config={
                     "Cambio (%)": st.column_config.TextColumn(alignment="right"),
                     "Descripción": st.column_config.TextColumn(width="medium"),
                     "Cant. anterior": st.column_config.NumberColumn(format="%,.2f"),
                     "Cant. nueva": st.column_config.NumberColumn(format="%,.2f"),
                     "Diferencia": st.column_config.NumberColumn(format="%,.2f"),
                     "Diferencia (S/)": st.column_config.NumberColumn(format="%,.2f")})


def mostrar_resultado(r: dict) -> None:
    st.divider()
    st.header(f"Resultado: {escapar_md(r['nombre'])}")
    obs = pd.DataFrame(r["observaciones"], columns=["nivel"])
    cuenta = obs["nivel"].value_counts()
    c1, c2, c3 = st.columns([1, 2, 2])
    c1.metric("Partidas consolidadas", f"{r['n_partidas']:,}")
    c2.metric("Costo directo total", soles(r["costo_total"]))
    c3.metric("Errores / advertencias",
              f"{int(cuenta.get('error', 0))} / {int(cuenta.get('advertencia', 0))}",
              help=f"Además hay {int(cuenta.get('info', 0))} observaciones informativas.")

    st.subheader("Costo por especialidad")
    esp = pd.DataFrame(r["costo_por_especialidad"])
    if esp.empty:
        st.caption("No hay partidas para graficar.")
    else:
        grafico = alt.Chart(esp).mark_bar(color="#1f5fbf").encode(
            x=alt.X("especialidad:N", sort=None, title="Especialidad",
                    axis=alt.Axis(labelAngle=0)),
            y=alt.Y("costo:Q", title="Costo (S/)"),
            tooltip=[alt.Tooltip("especialidad:N", title="Especialidad"),
                     alt.Tooltip("costo:Q", title="Costo (S/)", format=",.2f")])
        st.altair_chart(grafico, width="stretch")

    st.subheader("Presupuesto")
    st.dataframe(tabla_presupuesto(r["partidas"]), hide_index=True, width="stretch",
                 column_config=CONFIG_NUMEROS)

    st.subheader("Observaciones")
    niveles = st.multiselect("Niveles a mostrar", NIVELES, default=["advertencia", "error"],
                           placeholder="Elija niveles",
                             key=f"niveles_{r['id']}")
    df_obs = tabla_observaciones(r["observaciones"])
    st.dataframe(df_obs[df_obs["Nivel"].isin(niveles)], hide_index=True, width="stretch",
                 column_config={"Fila": st.column_config.TextColumn(alignment="right")})

    if r["comparacion"]:
        mostrar_comparacion(r["comparacion"])

    try:
        datos, nombre_xlsx = api_excel(r["id"])
        st.download_button("Descargar Excel", datos, file_name=nombre_xlsx, mime=TIPO_XLSX,
                           type="primary", key=f"descarga_{r['id']}")
    except ErrorApi as e:
        st.error(str(e))


def ejecutar(accion, *args) -> None:
    """Corre una llamada de procesamiento y guarda el resultado en la sesión."""
    try:
        with st.spinner("Procesando los archivos…"):
            st.session_state["resultado"] = accion(*args)
    except ErrorApi as e:
        st.session_state.pop("resultado", None)
        st.error(str(e))


def pagina_procesar() -> None:
    st.header("Procesar metrados")
    try:
        versiones = api_versiones()
    except ErrorApi as e:
        st.error(str(e))
        return

    if st.button("Probar con archivos de ejemplo", type="primary"):
        ejecutar(api_procesar_ejemplo)

    st.markdown("**O suba sus propios archivos**")
    archivos = st.file_uploader("Metrados (Excel o PDF, hasta 10 archivos de 5 MB)",
                                type=["xlsx", "pdf"], accept_multiple_files=True)
    uso_precios = st.radio("Lista de precios", ["Usar la de ejemplo", "Subir mi Excel"],
                           horizontal=True)
    precios = None
    if uso_precios == "Subir mi Excel":
        precios = st.file_uploader("Lista de precios (.xlsx)", type=["xlsx"])
    nombre = st.text_input("Nombre de la versión (obligatorio)",
                           placeholder="Entrega 2 – planos rev. B")
    etiquetas = {v["id"]: f"{v['nombre']} ({fecha_legible(v['fecha'])})" for v in versiones}
    comparar_con = st.selectbox("Comparar con (opcional)", [None, *etiquetas],
                                format_func=lambda i: "Ninguna" if i is None else etiquetas[i])

    if st.button("Procesar"):
        if not archivos:
            st.error("Suba al menos un archivo de metrados.")
        elif uso_precios == "Subir mi Excel" and precios is None:
            st.error("Suba su lista de precios (.xlsx) o elija usar la de ejemplo.")
        elif not nombre.strip():
            st.error("El nombre de la versión es obligatorio.")
        else:
            ejecutar(api_procesar, archivos, precios, nombre.strip(), comparar_con)

    if "resultado" in st.session_state:
        mostrar_resultado(st.session_state["resultado"])


def pagina_historial() -> None:
    st.header("Historial de versiones")
    try:
        versiones = api_versiones()
    except ErrorApi as e:
        st.error(str(e))
        return
    if not versiones:
        st.info("Todavía no hay versiones guardadas.")
        return
    df = pd.DataFrame([{
        "Fecha": fecha_legible(v["fecha"]), "Nombre": v["nombre"], "Partidas": v["n_partidas"],
        "Costo total (S/)": v["costo_total"], "Ejemplo": "Sí" if v["es_ejemplo"] else "No"}
        for v in versiones])
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={"Costo total (S/)": st.column_config.NumberColumn(format="%,.2f")})

    etiquetas = {v["id"]: f"{v['nombre']} ({fecha_legible(v['fecha'])})" for v in versiones}
    ids = list(etiquetas)

    st.subheader("Descargar el Excel de una versión")
    elegida = st.selectbox("Versión", ids, format_func=etiquetas.get, key="hist_version")
    try:
        datos, nombre_xlsx = api_excel(elegida)
        st.download_button("Descargar Excel", datos, mime=TIPO_XLSX, file_name=nombre_xlsx,
                           key="hist_descarga")
    except ErrorApi as e:
        st.error(str(e))

    st.subheader("Comparar dos versiones")
    if len(ids) < 2:
        st.caption("Se necesitan al menos dos versiones.")
        return
    col1, col2 = st.columns(2)
    por_nombre = {v["nombre"]: v["id"] for v in versiones if v["es_ejemplo"]}
    id_a, id_b = por_nombre.get(NOMBRE_EJEMPLO_A), por_nombre.get(NOMBRE_EJEMPLO_B)
    if id_a is not None and id_b is not None:
        ind_anterior, ind_nueva = ids.index(id_a), ids.index(id_b)
    else:
        ind_anterior, ind_nueva = min(1, len(ids) - 1), 0
    anterior = col1.selectbox("Versión anterior", ids, format_func=etiquetas.get,
                              index=ind_anterior, key="cmp_anterior")
    nueva = col2.selectbox("Versión nueva", ids, format_func=etiquetas.get,
                           index=ind_nueva, key="cmp_nueva")
    if anterior == nueva:
        st.warning("Elija dos versiones distintas.")
        return
    try:
        comparacion = api_comparar(anterior, nueva)
        mostrar_comparacion(comparacion)
        datos, nombre_xlsx = api_comparar_xlsx(anterior, nueva)
        st.download_button("Descargar Excel de la comparación", datos, mime=TIPO_XLSX,
                           file_name=nombre_xlsx, key=f"cmp_descarga_{anterior}_{nueva}")
    except ErrorApi as e:
        st.error(str(e))


def main() -> None:
    st.set_page_config(page_title="Procesador de Metrados", page_icon="📐", layout="wide")
    st.title("Procesador de Metrados")
    st.markdown(
        "Un **metrado** es la lista de cantidades de obra (muros, concreto, acero…) que se mide "
        "en los planos. Este programa **lee** las planillas en Excel y PDF, las **limpia**, "
        "**consolida** las partidas repetidas y arma el **presupuesto** automáticamente, con "
        "observaciones sobre lo que encontró y comparación entre versiones. "
        "Proyecto: *Edificio Multifamiliar Demo*.")

    if "servidor_listo" not in st.session_state:
        try:
            with st.spinner("Despertando el servidor (puede tardar hasta 1 minuto)…"):
                despertar_servidor()
            st.session_state["servidor_listo"] = True
        except ErrorApi as e:
            st.error(str(e))
            st.stop()

    pagina = st.sidebar.radio("Menú", ["Procesar", "Registrar metrado", "Historial"])
    if pagina == "Procesar":
        pagina_procesar()
    elif pagina == "Registrar metrado":
        from registro import pagina_registro  # `web/` está en sys.path al ejecutar el script
        pagina_registro(SimpleNamespace(**globals()))
    else:
        pagina_historial()

    st.divider()
    st.caption("Datos ficticios — proyecto de portafolio")


main()
