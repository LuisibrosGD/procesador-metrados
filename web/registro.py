"""Sección «Registrar metrado» de la página (Streamlit).

No importa `app.py` (se ejecuta como script y se volvería a ejecutar): recibe sus
ayudantes en el parámetro `h`, un objeto con `_llamar`, `_json`, `ErrorApi`, etc.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

MEDIDAS_POR_UNIDAD = {"m": ("largo",), "m²": ("largo", "ancho"), "m³": ("largo", "ancho", "alto")}
ALIAS_UNIDAD = {  # misma tabla que `_UNIDADES` de procesador/limpieza.py (solo longitud/área/volumen)
    "m": "m", "ml": "m", "mt": "m", "mts": "m",
    "m2": "m²", "m²": "m²", "mt2": "m²", "mts2": "m²",
    "m3": "m³", "m³": "m³", "mt3": "m³", "mts3": "m³"}
ETIQUETA_MEDIDA = {"largo": "Largo (m)", "ancho": "Ancho (m)", "alto": "Alto (m)",
                   "cantidad": "Cantidad"}
REGLA = "m → largo; m² → largo × ancho; m³ → largo × ancho × alto; otras unidades → cantidad."
MEDIDAS = ("largo", "ancho", "alto", "cantidad")


def medidas_de(unidad: str) -> tuple[str, ...]:
    """Misma regla que `medidas_requeridas` del motor, replicada para la web."""
    u = (unidad or "").strip().lower().replace(".", "").replace(" ", "")
    return MEDIDAS_POR_UNIDAD.get(ALIAS_UNIDAD.get(u, ""), ("cantidad",))


def _api_catalogo(h) -> list[dict]:
    return _cache_catalogo(h._llamar, h._json)


@st.cache_data(ttl=600, show_spinner=False)
def _cache_catalogo(_llamar, _json) -> list[dict]:
    return _json(_llamar("GET", "/catalogo"))


@st.cache_data(ttl=600, show_spinner=False)
def _cache_excel(_h, borrador_id: int, version: str) -> tuple[bytes, str]:
    r = _h._llamar("GET", f"/borradores/{borrador_id}/excel", timeout=120)
    return r.content, _h._nombre_descarga(r, f"borrador_{borrador_id}.xlsx")


def _entrada(codigo: str, elemento: str, veces: float, medidas: dict) -> dict:
    cuerpo = {"codigo": codigo, "elemento": elemento, "veces": veces}
    cuerpo.update({m: medidas.get(m) for m in MEDIDAS})
    return cuerpo


def _campos_medidas(unidad: str, valores: dict | None = None) -> dict:
    """Muestra solo las medidas que pide la unidad; devuelve {medida: valor}."""
    valores = valores or {}
    campos = {}
    for m in medidas_de(unidad):
        campos[m] = st.number_input(ETIQUETA_MEDIDA[m], min_value=0.0, step=0.1, format="%.3f",
                                    value=float(valores.get(m) or 0.0), key=f"medida_{m}_{unidad}"
                                    f"_{valores.get('id', 'nuevo')}")
    return campos


def _tabla(filas: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(filas, columns=["codigo", "descripcion", "unidad", "elemento", "veces",
                                      "largo", "ancho", "alto", "cantidad", "parcial"])
    for c in ("veces", "largo", "ancho", "alto", "cantidad", "parcial"):
        df[c] = df[c].map(lambda v: "" if v is None or pd.isna(v) else f"{v:,.2f}")
    df["descripcion"] = df["descripcion"].fillna("(partida fuera del catálogo)")
    df["unidad"] = df["unidad"].fillna("")
    return df.rename(columns={
        "codigo": "Código", "descripcion": "Descripción", "unidad": "Unidad",
        "elemento": "Elemento", "veces": "Veces", "largo": "Largo", "ancho": "Ancho",
        "alto": "Alto", "cantidad": "Cantidad", "parcial": "Parcial"})


def _subtotales(filas: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame([f for f in filas if f["parcial"] is not None],
                      columns=["codigo", "descripcion", "unidad", "parcial"])
    if df.empty:
        return df
    g = df.groupby(["codigo", "descripcion", "unidad"], as_index=False)["parcial"].sum()
    return g.rename(columns={"codigo": "Código", "descripcion": "Descripción",
                             "unidad": "Unidad", "parcial": "Subtotal"})


def _formulario_nueva(h, borrador_id: int, catalogo: list[dict]) -> None:
    st.subheader("Agregar una fila")
    st.caption(REGLA)
    orden = ["Estructuras", "Arquitectura", "Instalaciones"]
    existentes = {p["especialidad"] for p in catalogo}
    especialidades = [e for e in orden if e in existentes] + sorted(existentes - set(orden))
    n = st.session_state.get("form_n", 0)
    esp = st.selectbox("Especialidad", especialidades, key="nueva_esp")
    partidas = {p["codigo"]: p for p in catalogo if p["especialidad"] == esp}
    codigo = st.selectbox("Partida", list(partidas), key=f"nueva_partida_{esp}_{n}",
                          format_func=lambda c: f"{c} – {partidas[c]['descripcion']} "
                                                f"({partidas[c]['unidad']})")
    unidad = partidas[codigo]["unidad"]
    with st.form(f"form_nueva_{n}"):
        elemento = st.text_input("Elemento", placeholder="Ej.: Zapata Z-1")
        veces = st.number_input("Veces", min_value=0.0, value=1.0, step=1.0)
        medidas = _campos_medidas(unidad, {"id": f"nuevo{n}"})
        enviar = st.form_submit_button("Agregar fila", type="primary")
    if enviar:
        try:
            h._llamar("POST", f"/borradores/{borrador_id}/filas",
                      json=_entrada(codigo, elemento.strip(), veces, medidas))
            st.session_state["form_n"] = n + 1
            st.session_state["aviso_registro"] = "Fila agregada."
            st.rerun()
        except h.ErrorApi as e:
            st.error(str(e))


def _formulario_edicion(h, borrador_id: int, filas: list[dict], catalogo: list[dict]) -> None:
    st.subheader("Editar o borrar una fila")
    por_id = {f["id"]: f for f in filas}
    fila_id = st.selectbox(
        "Fila a editar/borrar", list(por_id), key="fila_sel",
        format_func=lambda i: f"{i} – {por_id[i]['codigo']} – {por_id[i]['elemento']}")
    f = por_id[fila_id]
    unidad = f["unidad"] or ""
    if f["unidad"] is None:
        st.warning("Esta partida ya no está en el catálogo; solo puede borrarla.")
    guardar = False
    if f["unidad"] is not None:
        with st.form(f"form_edicion_{fila_id}"):
            etiquetas = {p["codigo"]: f"{p['codigo']} – {p['descripcion']} ({p['unidad']})"
                         for p in catalogo}
            st.text_input("Partida", value=etiquetas.get(f["codigo"], f["codigo"]), disabled=True)
            elemento = st.text_input("Elemento", value=f["elemento"])
            veces = st.number_input("Veces", min_value=0.0, value=float(f["veces"]), step=1.0)
            medidas = _campos_medidas(unidad, {**f})
            guardar = st.form_submit_button("Guardar cambios", type="primary")
    if guardar:
        try:
            h._llamar("PUT", f"/borradores/{borrador_id}/filas/{fila_id}",
                      json=_entrada(f["codigo"], elemento.strip(), veces, medidas))
            st.session_state["aviso_registro"] = "Fila actualizada."
            st.rerun()
        except h.ErrorApi as e:
            st.error(str(e))
    if st.button("Borrar esta fila", key=f"borrar_{fila_id}"):
        try:
            h._llamar("DELETE", f"/borradores/{borrador_id}/filas/{fila_id}")
            st.session_state["aviso_registro"] = "Fila borrada."
            st.rerun()
        except h.ErrorApi as e:
            st.error(str(e))


def _procesar(h, borrador_id: int, versiones: list[dict]) -> None:
    st.subheader("Procesar este metrado")
    archivos = st.file_uploader("Agregar archivos Excel/PDF (opcional)", type=["xlsx", "pdf"],
                                accept_multiple_files=True, key="reg_archivos")
    nombre = st.text_input("Nombre de la versión (obligatorio)", key="reg_nombre_version",
                           placeholder="Entrega 3 – registro manual")
    etiquetas = {v["id"]: f"{v['nombre']} ({h.fecha_legible(v['fecha'])})" for v in versiones}
    comparar_con = st.selectbox("Comparar con (opcional)", [None, *etiquetas], key="reg_comparar",
                                format_func=lambda i: "Ninguna" if i is None else etiquetas[i])
    if st.button("Procesar este metrado", type="primary"):
        if not nombre.strip():
            st.error("El nombre de la versión es obligatorio.")
            return

        def accion():
            files = [("archivos", (a.name, a.getvalue())) for a in archivos]
            datos = {"nombre": nombre.strip()}
            if comparar_con is not None:
                datos["comparar_con"] = str(comparar_con)
            return h._json(h._llamar("POST", f"/borradores/{borrador_id}/procesar", timeout=120,
                                     files=files or None, data=datos))
        h.ejecutar(accion)


def pagina_registro(h) -> None:
    st.header("Registrar metrado")
    try:
        catalogo = _api_catalogo(h)
        borradores = h._json(h._llamar("GET", "/borradores"))
        versiones = h.api_versiones()
    except h.ErrorApi as e:
        st.error(str(e))
        return

    aviso = st.session_state.pop("aviso_registro", None)
    if aviso:
        st.success(aviso)

    with st.expander("Nuevo borrador", expanded=not borradores):
        with st.form("form_borrador", clear_on_submit=True):
            nombre_nuevo = st.text_input("Nombre del borrador")
            crear = st.form_submit_button("Crear borrador")
        if crear:
            try:
                creado = h._json(h._llamar("POST", "/borradores", json={"nombre": nombre_nuevo}))
                st.session_state["borrador_sel"] = creado["id"]
                st.session_state["aviso_registro"] = "Borrador creado."
                st.rerun()
            except h.ErrorApi as e:
                st.error(str(e))
    if not borradores:
        return

    etiquetas = {b["id"]: f"{b['nombre']} ({b['n_filas']} filas)" for b in borradores}
    if st.session_state.get("borrador_sel") not in etiquetas:
        st.session_state.pop("borrador_sel", None)
    borrador_id = st.selectbox("Borrador", list(etiquetas), key="borrador_sel",
                               format_func=etiquetas.get)
    try:
        b = h._json(h._llamar("GET", f"/borradores/{borrador_id}"))
    except h.ErrorApi as e:
        st.error(str(e))
        return
    filas = b["filas"]

    if b["es_ejemplo"]:
        st.info("Este borrador es un ejemplo y no se puede modificar. Cree un borrador nuevo "
                "para registrar filas. Sí puede procesarlo y descargarlo.")
    else:
        _formulario_nueva(h, borrador_id, catalogo)

    st.subheader("Filas del borrador")
    if filas:
        st.dataframe(_tabla(filas), hide_index=True, width="stretch", column_config={
            c: st.column_config.NumberColumn(format="%,.2f")
            for c in ("Veces", "Largo", "Ancho", "Alto", "Cantidad", "Parcial")})
        st.caption(f"Total de filas: {len(filas)}")
        sub = _subtotales(filas)
        if not sub.empty:
            st.markdown("**Subtotal por partida**")
            st.dataframe(sub, hide_index=True, width="stretch", column_config={
                "Subtotal": st.column_config.NumberColumn(format="%,.2f")})
    else:
        st.caption("Este borrador todavía no tiene filas.")

    if filas and not b["es_ejemplo"]:
        _formulario_edicion(h, borrador_id, filas, catalogo)

    try:
        datos, nombre_xlsx = _cache_excel(h, borrador_id, f"{b['modificado']}_{len(filas)}")
        st.download_button("Descargar como Excel", datos, file_name=nombre_xlsx,
                           mime=h.TIPO_XLSX, key=f"desc_borrador_{borrador_id}")
    except h.ErrorApi as e:
        st.error(str(e))

    _procesar(h, borrador_id, versiones)
    if "resultado" in st.session_state:
        h.mostrar_resultado(st.session_state["resultado"])
