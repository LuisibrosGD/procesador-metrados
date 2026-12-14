# Registro manual de metrados — Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Agregar al procesador una pestaña "Registrar metrado". Ahí se anotan filas con medidas (veces × largo × ancho × alto) en borradores guardados en la base de datos. Cada borrador se procesa con el mismo motor y se exporta a Excel.

**Architecture:** El cálculo y la conversión a `FilaMetrado` son funciones puras en `procesador/registro.py`, y `pipeline.procesar` recibe `filas_extra`. Los borradores son tablas nuevas en `api/db.py`, sus rutas van en `api/registro.py` (un APIRouter que `crear_app` incluye), y la página tiene su propia sección en `web/`.

**Tech Stack:** el mismo del proyecto (Python 3.13, openpyxl, FastAPI, SQLAlchemy 2, Streamlit, pytest).

**Spec:** `docs/superpowers/specs/2026-12-14-registro-manual-design.md` (amplía `2026-12-14-procesador-metrados-design.md`).

## Global Constraints

- Python en `.venv`: los comandos usan `.venv/Scripts/python -m ...`.
- Textos para el usuario y mensajes de error en español. Errores de la API con la forma `{"detalle": "..."}`.
- Datos ficticios ("Edificio Multifamiliar Demo"). Nunca una empresa real.
- Commits solo a nombre del usuario: **sin** `Co-Authored-By` ni ninguna atribución.
- No romper lo existente: los 140 tests actuales siguen en verde.
- Límites: 200 filas por borrador, 30 borradores de visitantes, medidas > 0 y ≤ `MAX_CANTIDAD` (1e9, en `procesador/limites.py`), nombre ≤ 120 caracteres, saneado igual que `_limpiar_nombre`.
- Mapa de especialidad por capítulo: 01–04 Estructuras, 05–09 Arquitectura, 10–13 Instalaciones; cualquier otro capítulo → "Sin especialidad".
- No crear pruebas que usen mucha memoria. No levantar servidores en los puertos 8000 ni 8501.

## Review Focus

1. **Medidas que no corresponden a la unidad** (por ejemplo "alto" en una partida en m², o falta "ancho" en m³). Se espera un 400 con mensaje claro y que no se guarde nada. → Tarea 1 (motor) y Tarea 3 (API).
2. **Un código del borrador que ya no existe en el catálogo** (por ejemplo, el usuario procesa con una lista de precios propia). Se espera una Observación y no un error 500. → Tarea 1.
3. **Procesar un borrador vacío sin archivos.** Se espera un 400 "El borrador no tiene filas". → Tarea 3.
4. **Unidades con mayúsculas o escritas de otra forma en el catálogo del usuario.** La regla de cálculo usa `normalizar_unidad`. → Tarea 1.
5. **Ida y vuelta Excel:** exportar y luego `leer_excel` debe dar las mismas cantidades por partida. → Tarea 2.

---

### Task 1: Motor del registro y `filas_extra` en el pipeline

**Files:**
- Create: `procesador/registro.py`
- Modify: `procesador/pipeline.py`
- Test: `tests/test_registro.py`

**Interfaces — Produces:**
```python
# procesador/registro.py
@dataclass
class FilaRegistro:
    codigo: str
    elemento: str
    veces: float = 1.0
    largo: float | None = None
    ancho: float | None = None
    alto: float | None = None
    cantidad: float | None = None

@dataclass
class PartidaCatalogo:
    codigo: str
    descripcion: str
    unidad: str
    precio_unitario: float
    especialidad: str

especialidad_de_codigo(codigo: str) -> str
medidas_requeridas(unidad: str) -> tuple[str, ...]
    # "m" -> ("largo",); "m²" -> ("largo","ancho"); "m³" -> ("largo","ancho","alto"); otra -> ("cantidad",)
calcular_parcial(unidad: str, fila: FilaRegistro) -> float
    # ValueError en español si faltan o sobran medidas, o si alguna (incluida veces) no está en (0, MAX_CANTIDAD]
catalogo_desde_precios(precios: dict[str, Precio]) -> list[PartidaCatalogo]   # ordenado por orden_codigo
filas_desde_registro(nombre: str, filas: list[FilaRegistro], catalogo: list[PartidaCatalogo]
                     ) -> tuple[list[FilaMetrado], list[Observacion]]
    # FilaMetrado(especialidad, codigo, descripcion, unidad, cantidad=parcial, archivo=f"Registro: {nombre}", ubicacion=elemento, fila=i+1)
    # código desconocido -> Observacion error "Partida <c> no está en el catálogo"; error de medidas -> Observacion error con el mensaje de calcular_parcial
```
`pipeline.procesar(..., filas_extra: tuple[list[FilaMetrado], list[Observacion]] | None = None, nombres_extra: list[str] | None = None)`:
- `filas_extra` se suma después de leer los archivos.
- `nombres_extra` se agrega a `Resultado.archivos` (por ejemplo `["Registro: Ampliación azotea"]`).
- Sin estos parámetros, el comportamiento es idéntico al actual.

- [ ] **Step 1: Escribir los tests que fallan**
  - `test_especialidad_de_codigo`: "02.01" → "Estructuras", "05.10" → "Arquitectura", "13.03" → "Instalaciones", "20.01" → "Sin especialidad".
  - `test_medidas_requeridas`: "m³" → ("largo","ancho","alto"); "M3" pasa por `normalizar_unidad` y da lo mismo; "kg" → ("cantidad",).
  - `test_calcular_parcial_m3`: 12 veces × 0.30 × 0.50 × 2.80 = 5.04 (approx).
  - `test_calcular_parcial_m`, `test_calcular_parcial_m2`, `test_calcular_parcial_kg` (veces 2 × cantidad 150.5 = 301.0).
  - `test_faltan_medidas`: m³ sin alto → ValueError con un mensaje que contiene "largo, ancho y alto".
  - `test_sobran_medidas`: m² con alto → ValueError.
  - `test_medida_fuera_de_rango`: largo 0, largo −1 y largo 2e9 → ValueError.
  - `test_filas_desde_registro`: 2 filas válidas + 1 con código desconocido + 1 con medidas malas → 2 FilaMetrado con `archivo == "Registro: X"` y 2 Observaciones de error.
  - `test_procesar_con_filas_extra`: `archivos_ejemplo("A")` + filas extra de un código ya existente → la cantidad de esa partida aumenta exactamente en el parcial extra, y "Registro: X" aparece en `archivos`.
  - `test_procesar_solo_registro`: `archivos=[]` + filas extra → presupuesto con esas partidas.
- [ ] **Step 2:** `.venv/Scripts/python -m pytest tests/test_registro.py -q` → FAIL
- [ ] **Step 3:** Implementar.
- [ ] **Step 4:** Ejecutar la suite completa → PASS.
- [ ] **Step 5: Commit** `git commit -m "Motor del registro manual de metrados"`

---

### Task 2: Exportar un borrador a Excel

**Files:**
- Create: `procesador/exportar_registro.py`
- Test: `tests/test_exportar_registro.py`

**Interfaces:**
- Consumes: Task 1 (`FilaRegistro`, `PartidaCatalogo`, `calcular_parcial`, `especialidad_de_codigo`).
- Produces: `exportar_borrador(nombre: str, filas: list[FilaRegistro], catalogo: list[PartidaCatalogo]) -> bytes`

**Formato del Excel:**
- Una hoja por especialidad (título = especialidad), en el orden Estructuras, Arquitectura, Instalaciones.
- Filas 1–3:
  - "Edificio Multifamiliar Demo";
  - "Metrado registrado: <nombre>";
  - "Especialidad: <X>".
- Fila 5, encabezado: `Ítem | Descripción | Und. | Elemento | Veces | Largo | Ancho | Alto | Parcial | Total`.
- Cuerpo, partida por partida (ordenadas por `orden_codigo`):
  - una fila de partida con código, descripción, unidad y el Total (la suma de los parciales);
  - debajo, sus filas de detalle sin código, con elemento, veces, medidas y Parcial.
- Valores, nunca fórmulas. Formato `#,##0.00`. Encabezado en negrita.
- Filas con código desconocido o medidas inválidas se omiten.

- [ ] **Step 1: Tests que fallan**
  - `test_ida_y_vuelta`: 5 filas (m, m², m³, kg, und) en 2 especialidades → `exportar_borrador`, luego `leer_excel(ArchivoEntrada("x.xlsx", bytes))` → por código, la suma de cantidades es igual a la suma de parciales, y no hay observaciones de nivel error ni advertencia.
  - `test_una_hoja_por_especialidad`: los nombres de las hojas.
  - `test_sin_formulas`: ninguna celda con `data_type == "f"`.
- [ ] **Steps 2–4:** FAIL → implementar → PASS (suite completa).
- [ ] **Step 5: Commit** `git commit -m "Exportar el metrado registrado a Excel"`

---

### Task 3: Borradores en la base de datos y rutas de la API

**Files:**
- Modify: `api/db.py` (tablas y funciones), `api/semilla.py` (borrador de ejemplo), `api/main.py` (incluir el router y compartir helpers)
- Create: `api/registro.py` (APIRouter)
- Test: `tests/test_registro_api.py`

**Interfaces — Produces** (`api/db.py`):
```python
class BorradorDB: id, nombre (Text), creado (DateTime tz), modificado (DateTime tz), es_ejemplo (bool), filas -> relationship(cascade="all, delete-orphan", order_by id)
class FilaRegistroDB: id, borrador_id FK, codigo, elemento (Text), veces (float), largo/ancho/alto/cantidad (float|None)
crear_borrador(s, nombre, es_ejemplo=False) -> int
listar_borradores(s) -> list[dict]   # id, nombre, n_filas, modificado ISO, es_ejemplo; más reciente primero
obtener_borrador(s, id) -> BorradorDB | None
agregar_fila(s, borrador_id, fila: FilaRegistro) -> int      # actualiza `modificado`
editar_fila(s, borrador_id, fila_id, fila: FilaRegistro) -> bool
borrar_fila(s, borrador_id, fila_id) -> bool
borrar_borrador(s, id) -> bool
podar_borradores(s, maximo=30) -> int
filas_de(b: BorradorDB) -> list[FilaRegistro]
```
`api/semilla.py`:
- `NOMBRE_BORRADOR_EJEMPLO = "Ampliación azotea – registro manual"`.
- `sembrar` también crea ese borrador si no hay ningún borrador de ejemplo. Lleva unas 6 filas verosímiles que cubran m, m², m³, kg y und, todas con códigos que existen en `datos_ejemplo/precios.xlsx`.

Rutas: las de la spec §4.5, exactamente.
- `GET /catalogo` devuelve `catalogo_desde_precios(leer_precios(precios_ejemplo()))` como lista de dicts.
- Un modelo Pydantic `FilaEntrada(codigo: str, elemento: str, veces: float = 1, largo/ancho/alto/cantidad: float | None = None)` valida el cuerpo JSON.
- El código debe existir en el catálogo de ejemplo → si no, 400 "Partida <c> no está en el catálogo".
- `calcular_parcial` lanza ValueError → 400 con su mensaje.
- El elemento se sanea con `normalizar_texto`, y si queda vacío → 400.
- Al pasar de 200 filas → 400 "El borrador ya tiene 200 filas".
- Borrar un borrador de ejemplo → 400 "El borrador de ejemplo no se puede borrar".
- `GET /borradores/{id}` devuelve el borrador con sus filas. Cada fila trae id, codigo, descripcion, unidad, especialidad, elemento, veces, las medidas y su parcial.
- `POST /borradores/{id}/procesar`:
  - es multipart, igual que `/procesar`: `nombre`, `archivos` opcional, `precios` opcional, `comparar_con` opcional;
  - convierte el borrador con `filas_desde_registro` usando el catálogo de **la lista de precios usada** (subida o de ejemplo);
  - si no hay archivos y el borrador está vacío → 400 "El borrador no tiene filas";
  - devuelve la misma respuesta JSON que `/procesar` y guarda la versión.
  - Para no duplicar código, reutiliza `_procesar_y_guardar` y los helpers de lectura de `api/main.py`. Si hay que moverlos a un módulo común, se hace.
- Después de crear un borrador se llama a `podar_borradores`.

- [ ] **Step 1: Tests que fallan.** Usan `TestClient(crear_app("sqlite://"))` dentro de un `with`.
  - `test_catalogo`: 53 partidas, cada una con especialidad.
  - `test_semilla_borrador`: hay 1 borrador de ejemplo con 6 filas o más.
  - `test_flujo_completo`: crear → agregar 3 filas → editar 1 → borrar 1 → `GET` muestra 2 filas con su parcial → procesar → 200 con `n_partidas >= 1` y `archivos` que contiene "Registro: …" → la versión aparece en `/versiones`.
  - `test_medidas_invalidas`: 400, y el número de filas no cambia (Review Focus 1).
  - `test_codigo_desconocido`: 400.
  - `test_procesar_borrador_vacio`: 400 (Review Focus 3).
  - `test_procesar_mezclado`: un borrador + un archivo de `datos_ejemplo/rev_A` → `archivos` contiene los dos.
  - `test_exportar_excel`: 200, content-type xlsx, nombre de archivo ASCII.
  - `test_no_borrar_ejemplo`: 400.
  - `test_limite_filas`: con el límite parchado a 3 → la 4.ª fila da 400.
  - `test_podar_borradores`: con el máximo parchado a 2, se borran los visitantes más antiguos y se conserva el de ejemplo.
  - `test_404`.
- [ ] **Steps 2–4:** FAIL → implementar → PASS (suite completa).
- [ ] **Step 5: Commit** `git commit -m "API de borradores para el registro manual"`

---

### Task 4: Pestaña "Registrar metrado" en la página

**Files:**
- Create: `web/registro.py` (la sección de la página; `web/app.py` la importa)
- Modify: `web/app.py` (menú: Procesar, Registrar metrado, Historial; reutilizar `mostrar_resultado` y los helpers HTTP)
- Tests: ninguno automático; py_compile y revisión en el navegador (la hace el controlador).

**Comportamiento** (spec §4.6):
- Selectbox de borradores (por id con `format_func`) + "Nuevo borrador" (nombre) → `POST /borradores`.
- `st.form` para agregar una fila:
  - especialidad, luego la partida (filtrada por especialidad, etiqueta "código – descripción (unidad)");
  - elemento y veces;
  - **solo** los campos de medida que pide la unidad (la misma regla que `medidas_requeridas`, replicada en la web o leída del catálogo: pasa la unidad por la API y decide en la web con un mapa pequeño);
  - los errores 400 se muestran con `st.error`.
- Tabla de filas con columnas en español y números `%,.2f`.
- Selectbox "Fila a editar/borrar" con formulario de edición y botón borrar.
- Total de filas y subtotal por partida (agrupado en la web).
- "Descargar como Excel" (`GET /borradores/{id}/excel`, con caché como las otras descargas).
- "Procesar este metrado": nombre de versión, "Comparar con", y opcional "Agregar archivos Excel/PDF" → muestra el resultado con la misma función que usa la pestaña Procesar.
- Un mensaje breve que explique la regla de medidas: "m → largo; m² → largo × ancho; m³ → largo × ancho × alto; otras unidades → cantidad".

- [ ] **Step 1:** Implementar.
- [ ] **Step 2:** `.venv/Scripts/python -m py_compile web/app.py web/registro.py`. Smoke con AppTest contra la API en el puerto **8010** (DATABASE_URL temporal en el scratchpad, `API_URL=http://localhost:8010`): abrir "Registrar metrado", elegir el borrador de ejemplo, comprobar que se ve la tabla y procesarlo sin excepciones. Detener uvicorn por su PID.
- [ ] **Step 3: Commit** `git commit -m "Página: pestaña Registrar metrado"`

---

### Task 5: README y capturas (controlador)

- [ ] Agregar al README la función "Registrar metrado": una fila en la tabla de funciones, un antes/después y las rutas nuevas de la API. Mencionar que exporta al mismo formato que lee.
- [ ] Captura `docs/capturas/registro.png` con el script de capturas.
- [ ] Suite completa en verde, commit `git commit -m "README: registro manual de metrados"`.
