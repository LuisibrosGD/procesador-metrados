# Registro manual de metrados — Diseño

Fecha: 2026-12-14 · Estado: aprobado en conversación (diseño propuesto y aceptado por el usuario)
Amplía: `2026-12-14-procesador-metrados-design.md`

## 1. Intención y porqué

El usuario esperaba que el proyecto 2 también permitiera **registrar** datos, como su proyecto 1. Hoy los metrados solo entran subiendo Excel o PDF. Se agrega una forma de **registrar el metrado a mano en la página**, como lo hace un practicante con una hoja de metrado: elemento, número de veces y medidas, y el programa calcula la cantidad.

Todo lo que ya existe se mantiene. Lo registrado entra al **mismo motor**: validación, presupuesto, comparación, historial y Excel.

## 2. Metas, no-metas y anti-metas

**Metas**
- Una pestaña "Registrar metrado" para elegir una partida del catálogo y agregar filas de detalle con medidas. La cantidad se calcula sola.
- Guardar el trabajo como **borrador** en la base de datos, para continuarlo otro día.
- Editar y borrar filas del borrador.
- Procesar un borrador con el motor de siempre, solo o mezclado con Excel/PDF subidos, y con comparación opcional contra una versión del historial.
- Exportar el borrador a Excel, en el formato que el programa ya sabe leer.

**No-metas**
- Cuentas de usuario y permisos (la demo es pública, como el resto).
- Partidas fuera del catálogo de precios.
- Fórmulas libres o medidas distintas a N° veces × largo × ancho × alto.
- Planos o importación desde CAD.

**Anti-metas**
- Que el registro manual use otra lógica de cálculo, distinta del motor.
- Que una medida mal escrita produzca una cantidad sin aviso. La API valida y rechaza con un mensaje en español.
- Que la demo pública se pueda llenar sin límite.

## 3. Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| A. Cantidad directa (solo un número) | El más simple | No se parece a una hoja de metrado real; el cálculo queda fuera del programa |
| **B. Medidas por fila (veces × largo × ancho × alto), con borradores** | Igual a como se metra en una oficina técnica; luce en el portafolio; reutiliza el motor | Más pantallas y tablas |
| C. Editar la tabla tipo Excel dentro de la página (data_editor libre) | Flexible | Difícil de validar; se pierde la ventaja del catálogo |

**Elegido: B**, propuesto por el asistente y aceptado por el usuario.

## 4. Diseño

### 4.1 Catálogo de partidas
- El catálogo es la **lista de precios de ejemplo** (`datos_ejemplo/precios.xlsx`, leída con `leer_precios`). Cada partida trae código, descripción, unidad y precio.
- *(Decisión del asistente)* La especialidad se deduce del capítulo del código, igual que en los datos de ejemplo: 01–04 Estructuras, 05–09 Arquitectura, 10–13 Instalaciones. Un capítulo fuera de esos rangos va a "Sin especialidad".

### 4.2 Regla de cálculo de cada fila de detalle
Campos de la fila: elemento/ubicación (texto, obligatorio, por ejemplo "Columna C-1, piso 2"), veces (número > 0, 1 por defecto), largo, ancho, alto y cantidad.

Según la unidad de la partida:

| Unidad | Medidas que se piden | Parcial |
|---|---|---|
| m | largo | veces × largo |
| m² | largo y ancho | veces × largo × ancho |
| m³ | largo, ancho y alto | veces × largo × ancho × alto |
| kg, und, pto, glb (y cualquier otra) | cantidad | veces × cantidad |

- Todas las medidas deben ser > 0 y ≤ 1e9 (`MAX_CANTIDAD`). Faltan medidas, o sobran → 400 "Para m³ se necesitan largo, ancho y alto".
- *(Decisión del asistente)* El parcial se calcula en el motor (función pura) y se **vuelve a calcular** al procesar. El valor guardado sirve solo para mostrarlo.

### 4.3 Borradores (base de datos)
- Tabla `borradores`: id, nombre (saneado, ≤ 120), fecha de creación, fecha de modificación, es_ejemplo.
- Tabla `filas_registro`: id, borrador_id (cascade), codigo, elemento, veces, largo, ancho, alto, cantidad (las medidas son nulas cuando no aplican).
- La descripción, la unidad y la especialidad se leen del catálogo al usarlas; no se guardan copias.
- Límites de la demo pública: 200 filas por borrador y 30 borradores de visitantes. Al pasar ese número se borran los más antiguos que no son de ejemplo, como `podar`.
- **Semilla:** un borrador de ejemplo, "Ampliación azotea – registro manual", con unas 6 filas que cubran m, m², m³, kg y und. No se puede borrar.

### 4.4 Motor
- `procesador/registro.py`:
  - `calcular_parcial(unidad, veces, largo, ancho, alto, cantidad) -> float`, que lanza `ValueError` con un mensaje en español cuando faltan o sobran medidas;
  - `especialidad_de_codigo(codigo) -> str`;
  - `filas_desde_registro(nombre_borrador, filas, catalogo) -> tuple[list[FilaMetrado], list[Observacion]]`.
    - El `archivo` de cada FilaMetrado es "Registro: <nombre>" y la `ubicacion` es el elemento.
    - Un código que ya no está en el catálogo produce una Observación de error y la fila no se usa.
- `pipeline.procesar(...)` recibe un nuevo parámetro opcional `filas_extra` (filas y observaciones ya convertidas), que se suma a lo leído de los archivos. Así sigue habiendo un solo camino.
- `procesador/salida_excel.py` (o un módulo nuevo `exportar_registro.py`): `exportar_borrador(nombre, filas, catalogo) -> bytes`.
  - Una hoja por especialidad, con la fila "Especialidad: X" y el encabezado `Ítem | Descripción | Und. | Elemento | Veces | Largo | Ancho | Alto | Parcial | Total`.
  - Una fila de partida con su Total y debajo sus filas de detalle con su Parcial. Es el formato peruano que `leer_excel` ya lee.
  - Prueba de ida y vuelta: exportar y luego leer debe dar las mismas cantidades.

### 4.5 API
| Método y ruta | Qué hace |
|---|---|
| `GET /catalogo` | Lista código, descripción, unidad, precio y especialidad |
| `GET /borradores` | Lista los borradores (id, nombre, n° de filas, fecha, es_ejemplo) |
| `POST /borradores` | Crea uno (nombre) |
| `GET /borradores/{id}` | Borrador con sus filas; cada fila trae descripción, unidad, especialidad y parcial calculado |
| `POST /borradores/{id}/filas` | Agrega una fila (JSON). Valida con `calcular_parcial` → 400 con mensaje |
| `PUT /borradores/{id}/filas/{fila_id}` | Edita una fila, con la misma validación |
| `DELETE /borradores/{id}/filas/{fila_id}` | Borra una fila |
| `DELETE /borradores/{id}` | Borra un borrador (400 si es de ejemplo) |
| `GET /borradores/{id}/excel` | Exporta a Excel |
| `POST /borradores/{id}/procesar` | multipart: `nombre`, `archivos[]` opcional (se mezclan), `precios` opcional, `comparar_con` opcional → misma respuesta que `/procesar`, y guarda la versión en el historial |

Mismas reglas que el resto de la API: `{"detalle": ...}`, 404 si no existe, nombres saneados, límites de tamaño, y un borrador vacío sin archivos → 400.

### 4.6 Página
Pestaña nueva **"Registrar metrado"** en el menú, entre Procesar e Historial:
1. Elegir un borrador o crear uno nuevo (nombre).
2. Formulario: especialidad, luego la partida (lista filtrada por especialidad, que muestra "código – descripción (unidad)"), elemento, veces y **solo las medidas que pide esa unidad**. Al enviarlo, la fila se agrega y se muestra el parcial.
3. Tabla de filas con especialidad, código, descripción, elemento, veces, medidas, parcial y unidad. Se elige una fila para editarla o borrarla.
4. Subtotal por partida y total de filas.
5. Botones "Procesar este metrado" (nombre de versión, comparar con, opción de agregar Excel/PDF), que muestra el mismo resultado que la pestaña Procesar, y "Descargar como Excel".

### 4.7 Pruebas
- Motor: cada unidad de la tabla §4.2; errores por medidas que faltan o sobran; `especialidad_de_codigo`; `filas_desde_registro` con un código desconocido; procesar con `filas_extra` mezclado con un Excel; ida y vuelta de la exportación.
- API: crear, agregar, editar, borrar, procesar (solo y mezclado con un archivo), exportar, 404, 400 por medidas, el borrador de ejemplo no se borra, límite de filas, poda de borradores.
- Página: py_compile y una revisión en el navegador.

## 5. Qué queda a criterio del constructor
Los nombres internos, el diseño exacto de la página (siempre en español y legible a 1440 px), cómo elegir la fila a editar (selectbox o selección de tabla) y los valores de la semilla de ejemplo (deben ser verosímiles).
