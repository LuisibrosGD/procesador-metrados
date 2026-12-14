# Procesador de Metrados — Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** El motor de Python lee metrados (Excel y PDF), los limpia, valida, consolida y presupuesta. Una API FastAPI usa el motor y guarda cada versión en un historial. La página Streamlit y el comando de terminal permiten usarlo y descargar un Excel con formato y gráficos.

**Architecture:** El paquete `procesador/` es Python puro, sin web, y recibe archivos como bytes (`ArchivoEntrada`). `api/` (FastAPI + SQLAlchemy) usa el motor y guarda el historial. `web/app.py` (Streamlit) solo llama a la API por HTTP. `cli.py` usa el motor directamente.

**Tech Stack:** Python 3.13, pandas, openpyxl, pdfplumber, FastAPI, uvicorn, SQLAlchemy 2, psycopg 3, Streamlit, httpx, pytest; fpdf2 solo para generar datos de ejemplo.

**Spec:** `docs/superpowers/specs/2026-12-14-procesador-metrados-design.md`. Léela junto con este plan; las tablas de reglas (§6.3) y de rutas (§6.7) están allí.

## Global Constraints

- Python 3.13, en un entorno virtual `.venv` (`py -3.13 -m venv .venv`). Todos los comandos usan `.venv/Scripts/python -m ...`.
- Textos para el usuario, mensajes de Observación, nombres de hojas y de columnas: **en español**.
- Datos **ficticios**: proyecto "Edificio Multifamiliar Demo". Nunca un nombre, marca o dato de una empresa real.
- Commits **solo a nombre del usuario**: sin la línea `Co-Authored-By` ni ninguna atribución a Claude.
- Moneda S/ y formato de miles `#,##0.00`.
- Niveles de Observación, exactamente: `"info"`, `"advertencia"`, `"error"`.
- Estados de comparación, exactamente: `"nueva"`, `"eliminada"`, `"aumentó"`, `"disminuyó"`, `"sin cambio"`. Umbral de cambio: 0.01.
- Límites de la API: 5 MB por archivo, 10 archivos, solo `.xlsx` y `.pdf`, 50 versiones de visitantes como máximo.
- `DATABASE_URL` nunca se sube al repo. Si no existe, se usa `sqlite:///historial.db`.
- Hojas del Excel de salida, en este orden: `Resumen`, `Presupuesto`, `Metrado consolidado`, `Observaciones` y, cuando hay comparación, `Comparación`.

## Review Focus

1. **Celdas con fórmula sin valor guardado.** openpyxl con `data_only=True` las devuelve como `None`. Se espera una Observación "sin cantidad" y no un error del programa. → Test en Tarea 2.
2. **Archivo dañado o disfrazado.** Un `.xlsx` que en realidad es texto, o un PDF corrupto. Se espera una Observación *error* "no se pudo abrir" y que se procesen los demás archivos. → Test en Tarea 8.
3. **Ninguna hoja reconocible.** El resultado tiene cero partidas. Se espera que el Excel se genere igual, con los gráficos vacíos o sin gráfico, y que la API responda 200 con las Observaciones. → Tests en Tareas 7 y 11.
4. **Nombre de versión con tildes o guion largo** (por ejemplo, "Entrega 2 – rev. B"). Se espera que el nombre del archivo de descarga y el encabezado HTTP sean ASCII válidos y que no se caigan. → Tests en Tareas 7 y 11.
5. **`comparar_con` con un id que no existe.** Se espera 404 con un mensaje en español **antes** de procesar y sin guardar nada. → Test en Tarea 11.

---

## Estructura de archivos

| Archivo | Responsabilidad |
|---|---|
| `procesador/modelos.py` | Dataclasses compartidas |
| `procesador/limpieza.py` | Normalizar unidades, números, textos y encabezados |
| `procesador/lectura_tabla.py` | De "filas crudas" (listas de celdas) a `FilaMetrado` + Observaciones: encabezado, especialidad, partidas y detalle |
| `procesador/lectura_excel.py` | Abre el xlsx, recorre las hojas y llama a `leer_tabla` |
| `procesador/lectura_pdf.py` | Abre el PDF, junta las tablas de todas las páginas y llama a `leer_tabla` |
| `procesador/consolidacion.py` | Agrupa y suma con pandas, más las validaciones entre filas (reemplaza el `validacion.py` de la spec: las reglas de una fila están en `lectura_tabla`) |
| `procesador/presupuesto.py` | Lee el Excel de precios y cruza los precios |
| `procesador/comparacion.py` | Compara dos listas de partidas presupuestadas (pandas merge) |
| `procesador/salida_excel.py` | Escribe el libro de salida; lee la hoja `Presupuesto` de un libro anterior |
| `procesador/pipeline.py` | `procesar(...)` de punta a punta |
| `scripts/generar_ejemplos.py` | Genera `datos_ejemplo/` |
| `cli.py` | Comando de terminal |
| `api/db.py` | Motor SQLAlchemy, tablas y operaciones del historial |
| `api/semilla.py` | Versiones de ejemplo |
| `api/esquemas.py` | `Resultado` → JSON |
| `api/main.py` | Rutas FastAPI (`crear_app`) |
| `web/app.py` | Página Streamlit |
| `render.yaml`, `README.md` | Despliegue y portafolio |

---

### Task 1: Base del proyecto, modelos y limpieza

**Files:**
- Create: `.gitignore` (`.venv/`, `__pycache__/`, `*.db`, `.pytest_cache/`, `salida/`, `.env`), `requirements.txt`, `requirements-dev.txt`, `pyproject.toml` (solo `[tool.pytest.ini_options] testpaths=["tests"]`, `pythonpath=["."]`), `procesador/__init__.py`, `procesador/modelos.py`, `procesador/limpieza.py`
- Test: `tests/test_limpieza.py`

`requirements.txt`: pandas, openpyxl, pdfplumber, fastapi, uvicorn[standard], python-multipart, sqlalchemy>=2, psycopg[binary], streamlit, httpx, tzdata. `requirements-dev.txt`: `-r requirements.txt`, pytest, fpdf2.

**Interfaces — Produces** (`procesador/modelos.py`, todas `@dataclass`):
```python
Nivel = Literal["info", "advertencia", "error"]
ArchivoEntrada(nombre: str, contenido: bytes)
Observacion(archivo: str, ubicacion: str, fila: int | None, codigo: str | None, nivel: Nivel, mensaje: str)
FilaMetrado(especialidad: str, codigo: str, descripcion: str, unidad: str, cantidad: float, archivo: str, ubicacion: str, fila: int)
PartidaConsolidada(especialidad: str, codigo: str, descripcion: str, unidad: str, cantidad: float, n_filas: int)
Precio(codigo: str, descripcion: str, unidad: str, precio_unitario: float)
PartidaPresupuesto(especialidad, codigo, descripcion, unidad: str, cantidad: float, precio_unitario: float | None, parcial: float, n_filas: int)
ItemComparacion(especialidad, codigo, descripcion, unidad: str, estado: str, cantidad_anterior: float, cantidad_nueva: float, diferencia: float, porcentaje: float | None, parcial_anterior: float, parcial_nuevo: float, diferencia_soles: float)
Comparacion(items: list[ItemComparacion], total_anterior: float, total_nuevo: float, diferencia_soles: float, porcentaje: float | None, nombre_anterior: str)
Resultado(nombre: str, fecha: datetime, archivos: list[str], partidas: list[PartidaPresupuesto], observaciones: list[Observacion], comparacion: Comparacion | None = None)
  # propiedades: costo_total -> float (suma de parciales), n_partidas -> int,
  # costo_por_especialidad() -> dict[str, float] (en orden de aparición)
```
`procesador/limpieza.py`:
```python
normalizar_texto(valor: object) -> str          # None -> ""; recorta y colapsa espacios
clave(valor: object) -> str                     # normalizar_texto, minúsculas, sin tildes ni puntos finales: "Descripción" -> "descripcion", "Und." -> "und"
normalizar_unidad(valor: object) -> str | None  # None si está vacía o es desconocida
convertir_numero(valor: object) -> tuple[float | None, Nivel | None]
orden_codigo(codigo: str) -> tuple               # "02.10.01" -> (2, 10, 1); lo que no sea número va al final
```

- [ ] **Step 1: Crear el entorno e instalar dependencias**

Run: `py -3.13 -m venv .venv && .venv/Scripts/python -m pip install -r requirements-dev.txt`
Expected: termina sin errores.

- [ ] **Step 2: Escribir los tests que fallan** (`tests/test_limpieza.py`)

```python
@pytest.mark.parametrize("entrada,esperado", [
    ("M3", "m³"), ("m3", "m³"), ("M³", "m³"), ("mt3", "m³"),
    ("kg", "kg"), ("KG", "kg"), ("Kg.", "kg"),
    ("m2", "m²"), ("M2", "m²"), ("ml", "m"), ("m.l.", "m"), ("m", "m"),
    ("und", "und"), ("u", "und"), ("pza", "und"), ("glb", "glb"),
    ("", None), (None, None), ("xyz", None)])
def test_normalizar_unidad(entrada, esperado): assert normalizar_unidad(entrada) == esperado

@pytest.mark.parametrize("entrada,valor,nota", [
    (12.5, 12.5, None), (3, 3.0, None),
    ("1,250.50", 1250.5, "info"), (" 45 ", 45.0, "info"), ("1 250.5", 1250.5, "info"),
    ("1,250", 1250.0, "info"), ("12,5", 12.5, "advertencia"), ("12,50", 12.5, "advertencia"),
    ("abc", None, None), ("", None, None), (None, None, None)])
def test_convertir_numero(entrada, valor, nota): assert convertir_numero(entrada) == (valor, nota)

def test_clave(): assert clave("  Descripción ") == "descripcion" and clave("Und.") == "und" and clave("ÍTEM") == "item"
def test_normalizar_texto(): assert normalizar_texto("  Concreto   f'c=210 ") == "Concreto f'c=210"
def test_orden_codigo(): assert sorted(["02.10", "02.2", "01"], key=orden_codigo) == ["01", "02.2", "02.10"]
```

- [ ] **Step 3: Ejecutar y ver que fallan**

Run: `.venv/Scripts/python -m pytest tests/test_limpieza.py -q`
Expected: FAIL (ImportError).

- [ ] **Step 4: Implementar `modelos.py` y `limpieza.py`**

La unidad se compara contra una tabla de equivalencias, usando la versión en minúsculas, sin puntos ni espacios. `convertir_numero` sigue la convención peruana: quita los espacios; si hay coma y punto, la coma es separador de miles; si hay una sola coma seguida de exactamente 3 dígitos, también es de miles; si hay una sola coma seguida de 1–2 dígitos, se lee como decimal y devuelve `"advertencia"`. Un `bool` no cuenta como número.

- [ ] **Step 5: Ejecutar y ver que pasan**

Run: `.venv/Scripts/python -m pytest -q` → Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add .gitignore requirements*.txt pyproject.toml procesador tests
git commit -m "Base del proyecto: modelos y reglas de limpieza"
```

---

### Task 2: Lectura de una tabla de metrado (encabezado, partidas y detalle)

**Files:**
- Create: `procesador/lectura_tabla.py`
- Test: `tests/test_lectura_tabla.py`

**Interfaces:**
- Consumes: `limpieza.*`, `FilaMetrado`, `Observacion`.
- Produces:
```python
especialidad_desde_nombre(nombre_archivo: str) -> str
  # "metrado_estructuras.xlsx" -> "Estructuras"; "metrado_instalaciones_sanitarias.pdf" -> "Instalaciones Sanitarias"; "" -> "Sin especialidad"
leer_tabla(filas: list[list[object]], archivo: str, ubicacion: str, especialidad: str) -> tuple[list[FilaMetrado], list[Observacion]]
  # filas: celdas crudas; la fila 1 de la lista es la fila 1 de la hoja (los números de fila de las Observaciones son 1-based)
  # especialidad: valor por defecto; lo reemplaza una celda "Especialidad: X" (o "Especialidad:" + la celda siguiente) encima del encabezado
```

Reglas (spec §6.2 y §6.3):
- El encabezado se busca en las primeras 20 filas.
- Roles, por `clave()`:
  - código ∈ {item, código, codigo, partida};
  - descripción ∈ {descripcion, partida};
  - unidad ∈ {und, unidad};
  - cantidad ∈ {total, metrado, cantidad, parcial};
  - "partida" es el código solo si no hay otra columna de código.
- Si la hoja no tiene encabezado, devuelve una Observación *error* "Hoja sin encabezado reconocible (se necesitan Código, Descripción, Unidad y Cantidad)" con `fila=None`, y nada más.

Algoritmo de filas (después del encabezado):
```
col_cant = primera existente en el orden total > metrado > cantidad > parcial
col_det  = "parcial" si existe y col_cant != parcial, si no col_cant
actual = None   # partida abierta: datos + suma_detalle + tiene_detalle
para cada fila:
  vacía o igual al encabezado               -> continuar
  con código:
    cerrar(actual)
    unidad y cantidad vacías                 -> título; actual = None
    unidad inválida                          -> error "Unidad vacía o desconocida: '<u>'"; actual = DESCARTADA (sus detalles se ignoran sin aviso)
    si no                                    -> actual = nueva partida (cantidad propia = convertir_numero(col_cant))
  sin código:
    valor = convertir_numero(col_det)
    valor None                               -> continuar (línea de texto)
    actual None                              -> error "Fila de detalle sin partida"
    actual DESCARTADA                        -> continuar
    si no                                    -> sumar a actual.suma_detalle
cerrar(actual) al final
cerrar(p):
  cantidad = propia si no es None, si no suma_detalle si tiene_detalle, si no -> error "Partida sin cantidad"
  si propia y tiene_detalle y |propia - suma| > 0.01 -> advertencia "El total (X) no coincide con la suma de parciales (Y); se usa el total"
  cantidad < 0 -> error "Cantidad negativa"; == 0 -> advertencia "Cantidad cero"
  unidad corregida (el texto original != el normalizado)         -> info "Unidad 'M3' normalizada a 'm³'"
  número leído desde texto                                       -> info/advertencia según convertir_numero
```

- [ ] **Step 1: Escribir los tests que fallan.** Cada test arma `filas` en memoria.
  - `test_especialidad_desde_nombre`: los 3 casos de arriba.
  - `test_encabezado_debajo_de_titulos`: 3 filas de título y luego el encabezado `["Ítem","Descripción","Und.","Metrado"]` → 1 `FilaMetrado` con `fila == 5`.
  - `test_especialidad_desde_celda`: una fila `["Especialidad:", "Estructuras"]` encima del encabezado → `especialidad == "Estructuras"`, aunque el valor por defecto sea "X".
  - `test_titulos_no_se_suman`: `["02","CONCRETO ARMADO",None,None]` no produce fila.
  - `test_detalle_con_total`: encabezado con `Parcial` y `Total`; la partida con Total 10.0 y detalles 4.0 + 6.0 → cantidad 10.0 y ninguna advertencia. Si los detalles son 4.0 + 5.0 → cantidad 10.0 y 1 advertencia que contiene "no coincide".
  - `test_detalle_sin_total`: encabezado con `Metrado`; la partida sin cantidad y detalles 2.5 + 2.5 → 5.0.
  - `test_detalle_huerfano`: un detalle antes de cualquier partida → error "Fila de detalle sin partida".
  - `test_cantidad_negativa_y_cero`: −3 → sin fila y error; 0 → fila y advertencia.
  - `test_unidad_vacia_descarta_y_silencia_detalle`: una partida sin unidad con 2 detalles → 1 solo error y ninguna fila.
  - `test_formula_sin_valor`: celda de cantidad `None` sin detalle → error "Partida sin cantidad" (Review Focus 1).
  - `test_info_unidad_y_texto`: unidad "M3" y cantidad "1,250.50" → `cantidad == 1250.5`, `unidad == "m³"` y 2 observaciones *info*.
  - `test_sin_encabezado`: devuelve `([], [obs])` con `obs.nivel == "error"`.
- [ ] **Step 2: Ejecutar** `.venv/Scripts/python -m pytest tests/test_lectura_tabla.py -q` → Expected: FAIL
- [ ] **Step 3: Implementar `lectura_tabla.py`** siguiendo el algoritmo.
- [ ] **Step 4: Ejecutar** → Expected: PASS
- [ ] **Step 5: Commit** `git commit -m "Lectura de tablas de metrado con filas de detalle"` (con los archivos de la tarea).

---

### Task 3: Lectura de Excel y PDF

**Files:**
- Create: `procesador/lectura_excel.py`, `procesador/lectura_pdf.py`
- Test: `tests/test_lectura_archivos.py` (los archivos se crean con openpyxl/fpdf2 en `tmp_path`)

**Interfaces:**
- Consumes: `leer_tabla`, `especialidad_desde_nombre`, `ArchivoEntrada`.
- Produces:
```python
leer_excel(archivo: ArchivoEntrada) -> tuple[list[FilaMetrado], list[Observacion]]
  # openpyxl.load_workbook(BytesIO, data_only=True, read_only=True); una llamada a leer_tabla por hoja; ubicacion = "Hoja <nombre>"
leer_pdf(archivo: ArchivoEntrada) -> tuple[list[FilaMetrado], list[Observacion]]
  # junta extract_tables() de todas las páginas en una sola lista (la tabla puede seguir en la página siguiente; el encabezado repetido se salta en leer_tabla)
  # pone delante una fila ["Especialidad:", X] si el texto de la página 1 contiene "Especialidad: X"
  # ubicacion = "PDF"; las filas son correlativas en la tabla unida
  # si no se extrae ningún texto -> ([], [error "PDF sin texto (¿escaneado?)"])
```
Ambas funciones dejan pasar las excepciones de apertura; el pipeline (Tarea 8) las convierte en Observaciones.

- [ ] **Step 1: Escribir los tests que fallan.**
  - `test_excel_dos_hojas`: un libro con 2 hojas válidas → filas de las dos, con `ubicacion` "Hoja A" y "Hoja B".
  - `test_excel_hoja_invalida_no_detiene`: una hoja sin encabezado + una válida → 1 error + filas de la válida.
  - `test_pdf_tabla_en_dos_paginas`: un PDF de fpdf2 con la tabla partida en 2 páginas y el encabezado repetido → se leen todas las partidas y "Especialidad: Instalaciones Sanitarias" se detecta.
  - `test_pdf_sin_texto`: un PDF de fpdf2 con una página en blanco → error "PDF sin texto".
- [ ] **Step 2: Ejecutar** `.venv/Scripts/python -m pytest tests/test_lectura_archivos.py -q` → FAIL
- [ ] **Step 3: Implementar** las dos funciones.
- [ ] **Step 4: Ejecutar** → PASS. Si pdfplumber no separa bien las columnas del PDF de fpdf2, dibuja la tabla con bordes de celda (`border=1`) en el generador: así pdfplumber detecta las líneas.
- [ ] **Step 5: Commit** `git commit -m "Lectura de metrados en Excel y PDF"`

---

### Task 4: Consolidación y validaciones entre filas

**Files:**
- Create: `procesador/consolidacion.py`
- Test: `tests/test_consolidacion.py`

**Interfaces — Produces:**
```python
consolidar(filas: list[FilaMetrado]) -> tuple[list[PartidaConsolidada], list[Observacion]]
```
- Usa `pandas.DataFrame.groupby(["especialidad","codigo","unidad"], sort=False)`: suma la cantidad, cuenta las filas y toma la primera descripción.
- Ordena por especialidad (en orden de aparición) y después por `orden_codigo`.
- Observaciones *advertencia* (con `archivo="(varios)"`, `ubicacion=""`, `fila=None`):
  - mismo (especialidad, código) con unidades distintas → "Partida <c> con unidades distintas: m³, m²; se suman por separado";
  - mismo código con descripciones distintas → "... descripciones distintas; se usa '<primera>'";
  - mismo código en dos especialidades → "Código <c> aparece en Estructuras y Arquitectura".

- [ ] **Step 1: Escribir los tests que fallan.**
  - `test_suma_duplicados`: 3 filas del mismo código (2 + 3 + 5) → 1 partida, `cantidad == 10`, `n_filas == 3`.
  - `test_unidades_distintas`: → 2 partidas y 1 advertencia que contiene "unidades distintas".
  - `test_descripciones_distintas`: → se usa la primera descripción y hay 1 advertencia.
  - `test_codigo_en_dos_especialidades`: → 2 partidas y 1 advertencia.
  - `test_orden`: los códigos "05.10", "05.2" y "01.1" salen ordenados por número.
  - `test_vacio`: `consolidar([]) == ([], [])`.
- [ ] **Step 2: Ejecutar** → FAIL. **Step 3: Implementar.** **Step 4: Ejecutar** → PASS.
- [ ] **Step 5: Commit** `git commit -m "Consolidación de partidas con pandas"`

---

### Task 5: Precios y presupuesto

**Files:**
- Create: `procesador/presupuesto.py`
- Test: `tests/test_presupuesto.py`

**Interfaces — Produces:**
```python
leer_precios(archivo: ArchivoEntrada) -> tuple[dict[str, Precio], list[Observacion]]
  # busca el encabezado en las primeras 20 filas de la primera hoja; columnas por clave(): codigo|item, descripcion, unidad|und, y una que empiece con "precio" o sea "p.u"/"pu"
  # filas con precio no numérico o negativo -> error y se omiten; sin encabezado -> error "Excel de precios sin encabezado reconocible"
presupuestar(partidas: list[PartidaConsolidada], precios: dict[str, Precio]) -> tuple[list[PartidaPresupuesto], list[Observacion]]
```
- Sin precio → `precio_unitario=None`, `parcial=0.0` y advertencia "Partida <c> sin precio unitario".
- Unidad distinta (después de `normalizar_unidad`) → `precio_unitario` = el precio encontrado, `parcial=0.0` y advertencia "Unidad del metrado (m³) distinta a la del precio (m²)".
- `parcial = cantidad * precio` sin redondear.

- [ ] **Step 1: Tests que fallan.**
  - `test_parcial`: 45 m³ × 420 → `parcial == 18900.0`.
  - `test_sin_precio`.
  - `test_unidad_distinta`.
  - `test_leer_precios_con_titulo`: un precio "1,250.00" como texto se lee como 1250.0.
  - `test_precio_negativo_se_omite`.
- [ ] **Steps 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5: Commit** `git commit -m "Presupuesto con lista de precios"`

---

### Task 6: Comparación de versiones

**Files:**
- Create: `procesador/comparacion.py`
- Test: `tests/test_comparacion.py`

**Interfaces — Produces:**
```python
comparar(anteriores: list[PartidaPresupuesto], nuevas: list[PartidaPresupuesto], nombre_anterior: str) -> Comparacion
```
- Usa pandas `merge(how="outer")` por (especialidad, código, unidad).
- Estado:
  - solo en nuevas → `"nueva"`;
  - solo en anteriores → `"eliminada"`;
  - `|dif| < 0.01` → `"sin cambio"`;
  - dif > 0 → `"aumentó"`;
  - dif < 0 → `"disminuyó"`.
- `diferencia_soles = parcial_nuevo − parcial_anterior`. En las partidas que faltan en un lado, la cantidad y el parcial de ese lado son 0.
- `porcentaje = dif / anterior * 100`, o `None` si `anterior == 0`.
- Los ítems se ordenan por `|diferencia_soles|` de mayor a menor.
- El porcentaje total es `None` si el total anterior es 0.

- [ ] **Step 1: Tests que fallan.**
  - `test_cinco_estados`: un caso que produce los 5 estados, con sus diferencias exactas.
  - `test_cambio_de_precio_sin_cambio_de_cantidad`: estado "sin cambio" y `diferencia_soles != 0`.
  - `test_totales`: anterior 1000 y nuevo 1100 → `diferencia_soles == 100` y `porcentaje == 10.0`.
  - `test_anterior_vacio`: todo es "nueva" y `porcentaje is None`.
- [ ] **Steps 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5: Commit** `git commit -m "Comparación entre versiones del metrado"`

---

### Task 7: Excel de salida

**Files:**
- Create: `procesador/salida_excel.py`
- Test: `tests/test_salida_excel.py`

**Interfaces — Produces:**
```python
escribir_excel(resultado: Resultado) -> bytes
nombre_archivo_salida(resultado: Resultado) -> str
  # "resumen_<slug>_<AAAA-MM-DD>.xlsx"; slug en ASCII: sin tildes, todo lo que no sea [a-z0-9] -> "-", sin guiones repetidos
leer_presupuesto_excel(contenido: bytes) -> list[PartidaPresupuesto]
  # lee la hoja "Presupuesto" de un libro creado por escribir_excel; salta las filas de subtotal; ValueError("El archivo no tiene la hoja Presupuesto") si falta
```
Contenido de las hojas (spec §6.6). En `Presupuesto`, las columnas exactas son: `Especialidad, Código, Descripción, Und., Cantidad, P.U. (S/), Parcial (S/), Filas origen`. Las filas de subtotal tienen "Subtotal <Especialidad>" en la columna Descripción y el resto vacío salvo Parcial. Al final va la fila "COSTO DIRECTO TOTAL".

Gráficos (`openpyxl.chart.BarChart`):
- `Resumen`: un gráfico de costo por especialidad y otro con el top 10 de partidas por parcial (`type="bar"`, barras horizontales).
- `Comparación`: un gráfico con el top 10 por `|diferencia_soles|`.
- Si no hay datos, el gráfico se omite y no se rompe nada.

Formato:
- encabezado con relleno de color;
- `freeze_panes` debajo del encabezado;
- `auto_filter` en las tablas;
- formato numérico `#,##0.00`;
- en `Observaciones`, relleno por nivel: gris `info`, ámbar `advertencia`, rojo `error`;
- en `Comparación`, la fuente de `diferencia_soles` en verde si es < 0 y en rojo si es > 0.

- [ ] **Step 1: Tests que fallan** (vuelven a abrir los bytes con openpyxl).
  - `test_hojas_en_orden` con y sin comparación.
  - `test_total_presupuesto`: la celda "COSTO DIRECTO TOTAL" es igual a `resultado.costo_total`.
  - `test_graficos`: `len(ws._charts) == 2` en Resumen.
  - `test_sin_partidas_no_falla` (Review Focus 3).
  - `test_nombre_archivo_ascii`: el nombre "Entrega 2 – planos rev. B" del 2026-12-14 da `"resumen_entrega-2-planos-rev-b_2026-12-14.xlsx"` (Review Focus 4).
  - `test_ida_y_vuelta`: `leer_presupuesto_excel(escribir_excel(r))` devuelve las mismas partidas: códigos, cantidades y parciales.
- [ ] **Steps 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5: Commit** `git commit -m "Excel de salida con formato y gráficos"`

---

### Task 8: Pipeline completo y datos de ejemplo

**Files:**
- Create: `procesador/pipeline.py`, `scripts/generar_ejemplos.py`, `datos_ejemplo/` (generados y versionados)
- Test: `tests/test_pipeline.py`

**Interfaces — Produces:**
```python
procesar(archivos: list[ArchivoEntrada], precios: ArchivoEntrada, nombre: str,
         anterior: tuple[str, list[PartidaPresupuesto]] | None = None,
         fecha: datetime | None = None) -> Resultado
  # elige el lector por extensión (.xlsx/.pdf, sin importar mayúsculas); otra extensión -> error "Tipo de archivo no permitido"
  # cualquier excepción al leer un archivo -> error "No se pudo abrir el archivo: <tipo de error>" y sigue con el resto
  # observaciones en orden: lectura (por archivo), consolidación, precios, presupuesto
  # anterior = (nombre_anterior, partidas) -> resultado.comparacion = comparar(...)
  # fecha por defecto: datetime.now(ZoneInfo("America/Lima"))  -- el paquete tzdata va en requirements.txt para Windows
RUTA_EJEMPLOS: Path  # <raíz>/datos_ejemplo
archivos_ejemplo(revision: Literal["A","B"]) -> list[ArchivoEntrada]
precios_ejemplo() -> ArchivoEntrada
```

Contenido de `scripts/generar_ejemplos.py` (spec §6.10):
- Todos los datos de las partidas están en constantes del propio script.
- En `rev_A`:
  - `metrado_estructuras.xlsx`: 3 filas de título, "Especialidad: Estructuras", formato con detalle (`Parcial` + `Total`), capítulos 01–04, unidades "M3"/"Kg.", 2 números como texto y 1 partida cuyo Total no coincide con sus parciales.
  - `metrado_arquitectura.xlsx`: formato simple, capítulos 05–09, 1 fila vacía, 1 cantidad negativa y 1 partida sin unidad.
  - `metrado_instalaciones.pdf`: fpdf2 con bordes, "Especialidad: Instalaciones", capítulos 10–13 y la tabla en 2 páginas.
- `rev_B`: los mismos archivos con cambios:
  - concreto en columnas +12 m³;
  - una partida de arquitectura eliminada;
  - una nueva (por ejemplo, "Enchape de cerámico en baños");
  - una que disminuye.
- `precios.xlsx`: un precio por cada código, excepto **uno** que falta a propósito.
- En total, 40–60 partidas consolidadas en rev_A. Los valores deben ser números normales; **nunca fórmulas**.

- [ ] **Step 1: Escribir y ejecutar el generador**

Run: `.venv/Scripts/python scripts/generar_ejemplos.py` → Expected: crea 7 archivos en `datos_ejemplo/`.

- [ ] **Step 2: Tests que fallan.**
  - `test_rev_A_punta_a_punta`:
    - 40 ≤ `n_partidas` ≤ 60;
    - 3 especialidades;
    - existe al menos 1 error que contiene "negativa", 1 que contiene "Unidad vacía", 1 advertencia "sin precio" y 1 advertencia "no coincide";
    - `costo_total == pytest.approx(sum(p.parcial ...))` y es > 0.
  - `test_rev_B_contra_A`: la comparación tiene al menos una partida en cada estado "nueva", "eliminada", "aumentó" y "disminuyó".
  - `test_archivo_danado`: un `ArchivoEntrada("x.xlsx", b"no soy excel")` + los archivos válidos → 1 error "No se pudo abrir" y las partidas de los válidos (Review Focus 2).
  - `test_extension_no_permitida`: un `.docx` → error "Tipo de archivo no permitido".
- [ ] **Steps 3–5:** FAIL → implementar `pipeline.py` → PASS (con toda la suite).
- [ ] **Step 6: Generar** `salida/ejemplo.xlsx` con un script de una sola línea y **abrirlo en Excel**. Revisar con los ojos que el formato y los gráficos se vean bien, y ajustarlos.
- [ ] **Step 7: Commit** `git commit -m "Pipeline completo y datos de ejemplo del Edificio Multifamiliar Demo"`

---

### Task 9: Comando de terminal

**Files:**
- Create: `cli.py`
- Test: `tests/test_cli.py`

**Interfaces — Produces:**
```python
main(argv: list[str] | None = None) -> int
```
- Uso: `python cli.py <carpeta> [--precios X] [--salida Y] [--comparar-con Z] [--nombre N]`.
- Toma todos los `*.xlsx`/`*.pdf` de la carpeta, sin entrar en subcarpetas.
- Valores por defecto:
  - `--precios`: `precios_ejemplo()`;
  - `--nombre`: el nombre de la carpeta;
  - `--salida`: `salida/<nombre_archivo_salida>`.
- `--comparar-con` usa `leer_presupuesto_excel` con el nombre del archivo como `nombre_anterior`.
- Imprime: archivos leídos, n° de partidas, costo directo total como `S/ 1,234,567.89`, observaciones por nivel y la ruta del archivo de salida.
- Devuelve 0 si funcionó. Devuelve 2 si la carpeta no existe o no tiene archivos, con un mensaje en español en stderr.

- [ ] **Step 1: Tests que fallan.**
  - `test_cli_rev_A(tmp_path, capsys)`: devuelve 0, el archivo existe y la salida impresa contiene "S/".
  - `test_cli_comparar`: procesa rev_A, después rev_B con `--comparar-con` → el libro tiene la hoja "Comparación".
  - `test_cli_carpeta_inexistente`: devuelve 2.
- [ ] **Steps 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5: Commit** `git commit -m "Comando de terminal"`

---

### Task 10: Historial (base de datos) y semilla

**Files:**
- Create: `api/__init__.py`, `api/db.py`, `api/semilla.py`
- Test: `tests/test_db.py`

**Interfaces — Produces** (`api/db.py`, SQLAlchemy 2 con `DeclarativeBase`):
```python
normalizar_url(url: str | None) -> str
  # None -> "sqlite:///historial.db"; "postgres://"/"postgresql://" -> "postgresql+psycopg://"
crear_motor(url: str | None) -> Engine   # crea las tablas con create_all
# tablas: versiones(id, nombre, fecha, archivos JSON-texto, costo_total, n_partidas, es_ejemplo bool, comparado_con int|None)
#         partidas(id, version_id FK, especialidad, codigo, descripcion, unidad, cantidad, precio_unitario|None, parcial, n_filas)
#         observaciones(id, version_id FK, archivo, ubicacion, fila|None, codigo|None, nivel, mensaje)
guardar_resultado(s: Session, r: Resultado, es_ejemplo: bool = False, comparado_con: int | None = None) -> int
listar_versiones(s: Session) -> list[dict]   # llaves: id, nombre, fecha (ISO), n_partidas, costo_total, es_ejemplo; más reciente primero
cargar_resultado(s: Session, version_id: int) -> Resultado | None
  # si la versión tiene comparado_con y esa versión existe, rearma resultado.comparacion con comparar()
podar(s: Session, maximo: int = 50) -> int   # borra las versiones más antiguas con es_ejemplo=False que pasen el máximo; devuelve cuántas borró
```
`api/semilla.py`: `sembrar(s: Session) -> None`. Si no hay ninguna versión con `es_ejemplo=True`, procesa rev_A ("Entrega 1 – planos rev. A") y después rev_B ("Entrega 2 – planos rev. B", comparada con A). Las dos se guardan como ejemplo.

- [ ] **Step 1: Tests que fallan.** Todos usan `crear_motor("sqlite://")` en memoria, con `StaticPool`.
  - `test_guardar_y_cargar`: con un Resultado pequeño, las partidas y observaciones vuelven iguales.
  - `test_listar_orden`.
  - `test_podar`: 3 de ejemplo + 55 de visitantes → `podar` devuelve 5 y las de ejemplo siguen ahí.
  - `test_sembrar_idempotente`: llamar 2 veces deja 2 versiones; la segunda tiene comparación al cargarla.
  - `test_normalizar_url`.
- [ ] **Steps 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5: Commit** `git commit -m "Historial en base de datos con versiones de ejemplo"`

---

### Task 11: API FastAPI

**Files:**
- Create: `api/esquemas.py`, `api/main.py`
- Test: `tests/test_api.py`

**Interfaces — Produces:**
```python
resultado_a_json(r: Resultado, version_id: int) -> dict
  # llaves: id, nombre, fecha, archivos, costo_total, n_partidas,
  #         costo_por_especialidad [{especialidad, costo}], partidas [...], observaciones [...], comparacion {...}|None
crear_app(database_url: str | None = None) -> FastAPI   # crea el motor y siembra al arrancar (lifespan)
app = crear_app(os.environ.get("DATABASE_URL"))
```
- Las rutas son exactamente las de la spec §6.7.
- Errores: `HTTPException` con `{"detalle": ...}`. Usa un manejador que cambie `detail` por `detalle`.
  - más de 5 MB → 413 "El archivo <n> supera 5 MB";
  - más de 10 archivos o 0 archivos → 400;
  - extensión distinta de .xlsx/.pdf → 400;
  - nombre vacío → 400;
  - id inexistente (incluido `comparar_con`, que se revisa **antes** de procesar) → 404 "No existe la versión <id>".
- La descarga del Excel lleva `Content-Disposition: attachment; filename="<nombre_archivo_salida>"`, que es ASCII.
- Después de guardar, se llama a `podar`.

- [ ] **Step 1: Tests que fallan.** Usan `TestClient(crear_app("sqlite://"))` dentro de un `with`, para que corra el lifespan.
  - `test_salud`.
  - `test_versiones_semilla`: 2 versiones.
  - `test_procesar_ejemplo`: 200, devuelve un `id` y `n_partidas > 0`.
  - `test_procesar_subiendo_archivos`: sube los archivos de rev_B, `comparar_con`=id de rev_A → `comparacion` no es None.
  - `test_descargar_excel`: el content-type es de xlsx y el nombre del archivo es ASCII (Review Focus 4).
  - `test_comparar_json_y_xlsx`.
  - `test_errores`: archivo de 6 MB → 413; `.docx` → 400; 11 archivos → 400; nombre vacío → 400; `comparar_con=999` → 404 y la cantidad de versiones no cambia (Review Focus 5).
  - `test_sin_hojas_reconocibles`: un xlsx sin encabezado → 200 y `n_partidas == 0` (Review Focus 3).
- [ ] **Steps 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5: Probar a mano:** `.venv/Scripts/python -m uvicorn api.main:app --port 8000`, abrir `http://localhost:8000/docs` y ejecutar `POST /procesar-ejemplo`.
- [ ] **Step 6: Commit** `git commit -m "API FastAPI para procesar metrados y consultar el historial"`

---

### Task 12: Página Streamlit

**Files:**
- Create: `web/app.py`, `.streamlit/config.toml` (tema claro, color principal azul)
- Tests: ninguno automático (spec §6.12); se verifica en el navegador.

**Interfaces:**
- Consumes: la API por HTTP (`httpx`). `API_URL = os.environ.get("API_URL", "http://localhost:8000")`.

La pantalla está aprobada en la spec §6.5:
- menú lateral "Procesar" / "Historial";
- tarjetas con `st.metric`;
- `st.bar_chart` del costo por especialidad;
- `st.dataframe` del presupuesto;
- observaciones con filtro por nivel;
- comparación si existe;
- `st.download_button` con los bytes de `GET /versiones/{id}/excel`;
- el botón "Probar con archivos de ejemplo".

Antes de la primera llamada, la página hace `GET /salud` con un timeout de 90 s, dentro de `st.spinner("Despertando el servidor (puede tardar hasta 1 minuto)…")`. Los errores 4xx se muestran con `st.error(respuesta.json()["detalle"])`.

- [ ] **Step 1: Implementar `web/app.py`.**
- [ ] **Step 2: Verificar en el navegador.** Levantar la API y `.venv/Scripts/python -m streamlit run web/app.py`, y luego:
  - procesar los ejemplos;
  - subir los archivos de rev_B comparando con rev_A;
  - descargar el Excel;
  - revisar la pestaña Historial;
  - probar a subir un `.docx` (debe salir un mensaje de error claro).
  - Sacar capturas en `docs/capturas/` (procesar.png, resultado.png, historial.png y excel.png).
- [ ] **Step 3: Commit** `git commit -m "Página web en Streamlit"`

---

### Task 13: Despliegue y README

**Files:**
- Create: `render.yaml`, `README.md`

`render.yaml` define dos `type: web`, `runtime: python`, `plan: free`, con `PYTHON_VERSION=3.13.3`:
- `metrados-api`:
  - build: `pip install -r requirements.txt`;
  - start: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`;
  - `DATABASE_URL` con `sync: false`.
- `metrados-web`:
  - start: `streamlit run web/app.py --server.port $PORT --server.address 0.0.0.0`;
  - `API_URL` con `fromService` (`type: web`, `name: metrados-api`, `envVarKey: RENDER_EXTERNAL_URL`). Si Render no permite esa llave, usar `sync: false` y documentarlo.

El `README.md` sigue el estilo del proyecto 1 (`../control-documentario/README.md`) y tiene estas secciones:
- título;
- link a la demo (se completa después del despliegue);
- captura;
- **El problema**: antes, a mano, ~2 h por entrega;
- **La solución**: tabla de funciones y "dónde está la automatización";
- **Impacto estimado**: de ~2 h a menos de 1 min, sin errores de copia, con cambios entre versiones visibles al instante;
- **Arquitectura**: diagrama de texto motor / API / web / CLI;
- **Stack**;
- **Cómo usarlo en local**: venv, generar ejemplos, levantar la API y la web, comando, tests;
- **Formato de los archivos de entrada**;
- **Cómo publicarlo**: Neon → Render, paso a paso, para que lo haga el usuario;
- **Limitaciones**: sin OCR, sin GG/utilidad/IGV, Render "se duerme";
- **Datos ficticios**.

- [ ] **Step 1: Escribir `render.yaml` y `README.md`.**
- [ ] **Step 2: Verificar** que toda la suite pasa: `.venv/Scripts/python -m pytest -q` → todo PASS.
- [ ] **Step 3: Commit** `git commit -m "Despliegue en Render y README de portafolio"`
- [ ] **Step 4 (con aprobación del usuario):** crear el repositorio **privado** `LuisibrosGD/procesador-metrados` con `gh repo create --private --source . --push`. Después, guiar al usuario en Neon y Render y poner el link de la demo en el README.
