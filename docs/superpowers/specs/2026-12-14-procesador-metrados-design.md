# Procesador de Metrados y Presupuestos — Diseño

Fecha: 2026-12-14 · Estado: borrador para aprobación

## 1. Intención y porqué

Es el proyecto 2 del portafolio de un estudiante de ingeniería que postula a una práctica preprofesional virtual en la oficina técnica de una empresa de ingeniería y construcción en Lima. La oferta pide automatizar tareas con Python y otras herramientas, y montar un **"backend básico para procesar archivos"**. El proyecto tiene que demostrar tres cosas: Python, manejo de datos y automatización de archivos, con un backend real y una demo publicada que se pueda poner en el CV.

**El problema (a mano):** en una oficina técnica, cada especialidad (Estructuras, Arquitectura, Instalaciones) entrega su metrado en un Excel con formato propio. Un metrado es la cuantificación de las partidas: m³ de concreto, kg de acero, m² de encofrado o de tarrajeo, etc. Alguien tiene que copiar todo a un solo libro, corregir las unidades mal escritas y los números guardados como texto, sumar las partidas repetidas, buscar el precio unitario de cada una, calcular el presupuesto y, cuando llegan planos nuevos, comparar a ojo qué cambió. Eso toma unas 2 horas por entrega y es fácil equivocarse.

**La solución (automático):** subes los archivos a una página web y el backend lee, limpia, valida, consolida y presupuesta. Además guarda la versión en un historial, la compara con una versión anterior y entrega un Excel con formato y gráficos en menos de un minuto.

Todos los datos son **ficticios**: proyecto "Edificio Multifamiliar Demo". No se usa el nombre, el logo ni los datos de ninguna empresa real.

## 2. Metas, no-metas y anti-metas

**Metas**
- Leer varios Excel de metrados con formatos distintos y PDF con tablas de texto.
- Limpiar y validar los datos, dejando cada problema registrado con su archivo y fila.
- Consolidar las partidas y calcular el presupuesto con un Excel de precios unitarios (uno de ejemplo, o uno que suba el usuario).
- Guardar cada procesamiento en un historial persistente y comparar dos versiones.
- Generar un Excel de salida con formato profesional y gráficos nativos de Excel.
- Ofrecer tres formas de uso: una API (FastAPI), una página web (Streamlit) que consume esa API y un comando de terminal.
- Tener una demo publicada con link (Render + Neon) y un README de portafolio en español.
- Probar el motor y la API con tests automáticos (pytest).

**No-metas**
- Leer PDF escaneados (OCR).
- Cuentas de usuario o login.
- Editar partidas desde la interfaz: la fuente de verdad son los archivos.
- Análisis de precios unitarios (ACU) o desagregado de mano de obra, materiales y equipos.
- Integración con S10 u otros programas comerciales de presupuestos.

**Anti-metas** (cosas que harían fracasar el proyecto aunque "funcione")
- Que el usuario no entienda qué hace ni dónde está la automatización.
- Que se pierdan cantidades sin aviso: toda fila descartada o corregida debe aparecer en Observaciones.
- Una demo pública que se rompe con un archivo raro (debe responder con un mensaje claro, nunca con un error 500 sin explicación).
- Datos o marca de una empresa real.
- Código mezclado con la interfaz que no se pueda probar.

## 3. Restricciones

- Python 3.13 (es la versión de la PC del usuario y del entorno de Render). Dependencias en `requirements.txt`.
- Hosting gratuito: **Render** (dos servicios web: API y página) y **Neon** (Postgres gratis) para el historial. En local, SQLite sin configurar nada. El servicio gratuito de Render "se duerme" tras ~15 min sin uso y tarda ~30–60 s en despertar. El README lo debe avisar.
- El usuario crea las cuentas de Render y Neon y conecta su GitHub. El asistente no crea cuentas; solo deja todo listo (`render.yaml`, variables de entorno) y lo guía.
- Repositorio **privado** en GitHub (cuenta del usuario). Render puede desplegar repos privados conectando GitHub.
- Límites de la demo pública: 5 MB por archivo, 10 archivos por procesamiento, solo `.xlsx` y `.pdf`.
- Commits solo a nombre del usuario, sin coautoría.
- Plazo: unos 2 días de trabajo.

## 4. Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| A. Motor + página Streamlit + comando (sin API) | El más simple; fácil de probar | No muestra un "backend" separado, que la oferta pide explícitamente |
| B. Todo en un solo script Streamlit | Rapidísimo | No se puede probar; mala impresión en GitHub |
| **C. Motor + API FastAPI + página Streamlit que consume la API + comando** | Demuestra un backend real; la API se puede mostrar sola (`/docs`); el motor sigue probándose por separado | Son dos servicios que desplegar; toma más tiempo |

**Elegido: C**, a pedido del usuario, porque muestra un backend como pide la oferta. El motor queda como un paquete independiente, así que los tests no dependen ni de la API ni de la página.

## 5. Decisiones tomadas con el usuario

- Alcance: **metrado + presupuesto**.
- Uso: **página web Streamlit + comando**, con **API FastAPI** como backend.
- Extras: **reporte de errores**, **gráficos en el Excel**, **lectura de tablas de PDF** (solo PDF con texto) y **comparación de versiones**.
- Precios: **Excel de precios** de ejemplo incluido; el usuario puede subir el suyo.
- Comparación: **historial guardado**; se elige una versión anterior del historial.
- Historial en la demo: **base de datos externa gratuita** (Postgres en Neon), que se conserva siempre.
- Demo **publicada con link**.
- Pantalla aprobada (ver §6.5).

## 6. Diseño

### 6.1 Estructura del repositorio

```
procesador-metrados/
├─ procesador/            ← el motor (Python puro, sin web)
│  ├─ modelos.py          Partida, Observacion, Resultado, Comparacion (dataclasses)
│  ├─ lectura_excel.py    detecta el encabezado y lee filas de cada hoja
│  ├─ lectura_pdf.py      extrae tablas con pdfplumber
│  ├─ limpieza.py         normaliza unidades, números y textos
│  ├─ validacion.py       genera Observaciones
│  ├─ consolidacion.py    agrupa y suma partidas
│  ├─ presupuesto.py      cruza con precios y calcula parciales
│  ├─ comparacion.py      diferencia entre dos versiones
│  ├─ salida_excel.py     escribe el libro con formato y gráficos (openpyxl)
│  └─ pipeline.py         procesar(archivos, precios) -> Resultado
├─ api/                   ← backend FastAPI
│  ├─ main.py             rutas
│  ├─ db.py               SQLAlchemy; DATABASE_URL (Postgres) o SQLite local
│  └─ semilla.py          carga 2 versiones de ejemplo si no existen
├─ web/app.py             ← página Streamlit (solo llama a la API por HTTP)
├─ cli.py                 ← comando: python cli.py carpeta/ [--precios x.xlsx] [--salida y.xlsx]
├─ datos_ejemplo/         Excel/PDF ficticios (generados por script, versionados)
├─ scripts/generar_ejemplos.py
├─ tests/
├─ render.yaml            despliegue de los 2 servicios
└─ README.md
```

### 6.2 Formato de entrada

**Excel de metrado** (uno por especialidad; puede tener varias hojas):
- Arriba puede haber filas de título (proyecto, especialidad, fecha). El motor **busca la fila de encabezado** con las columnas reconocidas. No asume que está en la fila 1.
- Columnas reconocidas, con sinónimos y sin importar mayúsculas ni tildes:
  - **Código**: "Item", "Ítem", "Código", "Partida".
  - **Descripción**: "Descripción", "Partida" (si hay otra columna para el código).
  - **Unidad**: "Und", "Und.", "Unidad".
  - **Cantidad**: "Metrado", "Cantidad", "Total", "Parcial".
  - **Opcional**: "Elemento", "Ubicación", "Nivel".
- Columnas obligatorias: código, descripción, unidad y cantidad. Si una hoja no las tiene, sale una Observación de nivel *error* ("hoja sin encabezado reconocible") y la hoja se omite. El resto sigue.
- **Especialidad:** se toma de una celda "Especialidad: …" en las filas de título. Si no existe, del nombre del archivo (`metrado_estructuras.xlsx` → Estructuras). Si tampoco, "Sin especialidad".
- Las filas de título o subtotal (código con formato de capítulo, como `02` o `02.01`, sin unidad ni cantidad) se tratan como **títulos** y no se suman.
- **Filas de detalle** *(decisión del asistente)*: es el formato típico peruano. Una fila de partida (con código, descripción y unidad) va seguida de filas de detalle **sin código** (elemento, nivel, medidas y "Parcial"). Reglas:
  - Si la hoja tiene columna **"Total"**, la cantidad de la partida es el Total de su fila. Los "Parcial" de las filas de detalle se suman solo para **verificar**: si la suma difiere del Total en más de 0.01, sale una Observación de *advertencia* y se usa el Total.
  - Si la hoja **solo** tiene "Parcial"/"Metrado"/"Cantidad" y la fila de partida no trae cantidad, la cantidad es la **suma de los parciales** de sus filas de detalle.
  - Una fila de detalle sin partida encima (sin código previo) se descarta con Observación de *error*.
  - Prioridad si hay varias columnas de cantidad: Total > Metrado > Cantidad > Parcial.
  - `rev_A/metrado_estructuras.xlsx` usa este formato con detalle. Arquitectura usa el formato simple (una fila por partida, sin detalle), para que se prueben los dos.

**PDF de metrado:** solo tablas de texto seleccionable. Se usa `pdfplumber.extract_tables()` en cada página y después se aplican la misma detección de encabezado y la misma limpieza que en Excel. Si un PDF no tiene texto (está escaneado), sale una Observación de nivel *error*: "PDF sin texto (¿escaneado?)".

**Excel de precios:** columnas Código, Descripción, Unidad, Precio unitario (S/). Hay uno de ejemplo, `datos_ejemplo/precios.xlsx`, que se usa si no se sube otro.

**Códigos de partida:** formato jerárquico tipo `02.01.03` (capítulo.subcapítulo.partida). Son ficticios y siguen el estilo de los presupuestos peruanos. *(Decisión del asistente)* Los códigos son **únicos en todo el proyecto**: cada especialidad tiene sus propios capítulos (01–04 Estructuras, 05–09 Arquitectura, 10–11 Instalaciones sanitarias, 12–13 Instalaciones eléctricas). Por eso el precio se busca **solo por código**. Si el mismo código aparece en dos especialidades distintas, sale una *advertencia* y ambas usan el mismo precio.

### 6.3 Reglas de limpieza y validación

Cada corrección automática y cada problema queda como una **Observación** con: archivo, hoja/página, fila, código, nivel (*info* = se corrigió solo, *advertencia* = se procesó pero hay que revisar, *error* = no se pudo usar) y mensaje en español.

| Caso | Acción | Nivel |
|---|---|---|
| Fila totalmente vacía | Se ignora en silencio | — |
| Unidad escrita distinto (`M3`, `m3`, `M³`, `mt3` → `m³`; `kg`, `KG`, `Kg.` → `kg`; `m2`, `M2` → `m²`; `ml`, `m.l.` → `m`; `und`, `u`, `pza` → `und`; `glb` → `glb`) | Se normaliza con una tabla de equivalencias | info |
| Número como texto (`"1,250.50"`, `" 45 "`, `"1 250.5"`) | Se convierte a número con la **convención peruana**: coma = miles, punto = decimal, los espacios se quitan *(decisión del asistente)* | info |
| Número de lectura dudosa: una sola coma seguida de 1–2 dígitos (`"12,5"`), que parece decimal europeo | Se lee como decimal (12.5) | advertencia |
| Espacios o mayúsculas raras en el código o la descripción | Se recortan y normalizan | — (silencioso) |
| Cantidad vacía o no numérica en una partida | Fila descartada | error |
| Cantidad negativa | Fila descartada | error |
| Cantidad cero | Se procesa | advertencia |
| Unidad desconocida o vacía | Fila descartada | error |
| Mismo código con unidades distintas (en uno o varios archivos) | Se suman por separado (código+unidad) | advertencia |
| Mismo código con descripciones distintas | Se usa la primera | advertencia |
| Partida sin precio en el Excel de precios | Aparece en el presupuesto con precio vacío y parcial 0 | advertencia |
| Unidad del metrado ≠ unidad del precio | Parcial 0 | advertencia |
| Archivo que no se puede abrir o tipo no permitido | Archivo omitido | error |

### 6.4 Consolidación, presupuesto y comparación

- **Consolidación:** se agrupa por (especialidad, código, unidad) y se suma la cantidad. Se guarda cuántas filas de origen aportó cada partida. Las cantidades se redondean a 2 decimales para mostrarlas, pero no al calcular.
- **Presupuesto:** parcial = cantidad × precio unitario, en soles (S/). Hay subtotales por especialidad y por capítulo (primer nivel del código) y un **costo directo total**. Gastos generales, utilidad e IGV **no** se calculan (sería meterse en el ACU, que es una no-meta). El README lo dice.
- **Comparación** (contra una versión elegida del historial), por (especialidad, código, unidad):
  - Cada partida queda como **nueva**, **eliminada**, **aumentó**, **disminuyó** o **sin cambio** (sin cambio = diferencia de cantidad < 0.01).
  - Por partida: cantidad anterior, cantidad nueva, diferencia, % de cambio y diferencia en soles.
  - Total: variación del costo directo en soles y en %.
  - *(Decisión del asistente)* **Diferencia en soles = parcial nuevo − parcial anterior**. Cada versión usa sus propios precios, así que un cambio de precio también se ve, aunque la cantidad esté "sin cambio". Una partida **nueva** vale +parcial nuevo y una **eliminada**, −parcial anterior.
  - El comando (§6.9) compara leyendo la hoja **"Presupuesto"** del Excel anterior, que tiene cantidades y parciales.

### 6.5 Interfaz (Streamlit, aprobada)

Menú lateral con dos pestañas:

**Procesar**
1. Zona para subir varios Excel/PDF de metrados.
2. Precios: "usar ejemplo" o "subir mi Excel".
3. Nombre de la versión (obligatorio; por ejemplo, "Entrega 2 – planos rev. B").
4. "Comparar con" (opcional): lista desplegable con las versiones del historial.
5. Botón **Procesar** y, mientras trabaja, un mensaje de espera. La primera vez avisa que el servidor puede tardar en despertar.
6. Resultado:
   - Tarjetas con partidas consolidadas, costo directo total y número de observaciones por nivel.
   - Gráfico de barras del costo por especialidad.
   - Tabla de presupuesto, que se puede ordenar y buscar.
   - Observaciones (filtrables por nivel).
   - Comparación, si se pidió.
   - Botón **Descargar Excel**.
7. Un botón "Probar con archivos de ejemplo" procesa los datos de ejemplo sin subir nada (ideal para quien abre la demo desde el CV).

**Historial**
- Tabla con fecha, nombre, número de partidas, costo total y si es de ejemplo.
- Para cada versión: volver a descargar su Excel, y elegir dos versiones cualesquiera para compararlas y descargar el Excel de comparación.

### 6.6 Excel de salida

Nombre: `resumen_<nombre-versión>_<fecha>.xlsx`. Hojas:

1. **Resumen:**
   - Cabecera: proyecto, versión, fecha y archivos procesados.
   - Tabla de costo por especialidad y costo directo total.
   - **Gráfico de barras** de costo por especialidad.
   - **Gráfico de barras horizontales** con las 10 partidas de mayor costo.
2. **Presupuesto:** especialidad, código, descripción, unidad, cantidad, P.U. (S/), parcial (S/), con subtotales por especialidad. Formato de miles, encabezado con color, filtros, paneles fijos y anchos de columna ajustados.
3. **Metrado consolidado:** la tabla consolidada con el número de filas de origen.
4. **Observaciones:** archivo, hoja/página, fila, código, nivel y mensaje. Cada nivel con su color (gris, ámbar, rojo).
5. **Comparación** (solo si se pidió):
   - Estado, cantidades, diferencia, %, y diferencia en S/.
   - Verde si bajó el costo y rojo si subió.
   - Un gráfico con las partidas de mayor variación en soles.

Los gráficos son **nativos de Excel** (`openpyxl.chart`), así que se pueden editar.

### 6.7 API (FastAPI)

| Método y ruta | Qué hace |
|---|---|
| `GET /salud` | Responde que el servicio está vivo (sirve para despertar el servidor). |
| `POST /procesar` | multipart: `archivos[]` (1–10), `precios` (opcional), `nombre` (obligatorio), `comparar_con` (id, opcional). Procesa, guarda en el historial y devuelve un JSON con: id, resumen, presupuesto, observaciones y comparación. |
| `POST /procesar-ejemplo` | Igual, pero con los archivos de ejemplo del servidor. |
| `GET /versiones` | Lista el historial (más reciente primero). |
| `GET /versiones/{id}` | Detalle JSON de una versión. |
| `GET /versiones/{id}/excel` | Descarga el Excel de esa versión. |
| `GET /comparar?anterior={id}&nueva={id}` | Devuelve la comparación en JSON. Con `&formato=xlsx`, la descarga como Excel. |

- Los errores de entrada (archivo muy grande, tipo no permitido, nombre vacío, id inexistente) responden 4xx con `{"detalle": "mensaje en español"}`.
- `/docs` (Swagger) queda visible porque sirve para mostrarla en la entrevista.
- CORS no hace falta, porque Streamlit llama a la API desde el servidor y no desde el navegador.

### 6.8 Historial (base de datos)

- SQLAlchemy con `DATABASE_URL`. Sin esa variable, se usa `sqlite:///historial.db`.
- Tablas:
  - `versiones`: id, nombre, fecha, archivos (texto), costo_total, n_partidas, es_ejemplo.
  - `partidas`: version_id, especialidad, código, descripción, unidad, cantidad, precio_unitario, parcial.
  - `observaciones`: version_id, archivo, ubicación, fila, código, nivel, mensaje.
- El Excel de cada versión **no se guarda**: se regenera desde la base de datos al descargarlo. Así la base de datos sigue siendo pequeña, dentro del límite gratuito de Neon.
- **Semilla:** al arrancar, si no existen, se crean 2 versiones de ejemplo ("Entrega 1 – planos rev. A" y "Entrega 2 – planos rev. B") a partir de `datos_ejemplo/`. Se marcan `es_ejemplo` y no se pueden borrar.
- **Protección de la demo:** se conservan como máximo 50 versiones de visitantes. Al pasar ese número se borran las más antiguas que no son de ejemplo. No hay forma de borrar desde la interfaz.

### 6.9 Comando

`python cli.py <carpeta> [--precios archivo.xlsx] [--salida resumen.xlsx] [--comparar-con resumen_anterior.xlsx]`

- Usa el motor directamente, sin API ni base de datos.
- Para comparar, lee la hoja "Presupuesto" de un Excel de salida anterior.
- Imprime en la terminal un resumen: archivos leídos, partidas, total y observaciones por nivel.

### 6.10 Datos de ejemplo

`scripts/generar_ejemplos.py` crea, y el repo versiona, los siguientes archivos:

- **Rev. A** (carpeta `datos_ejemplo/rev_A/`):
  - `metrado_estructuras.xlsx`: concreto, acero y encofrado por elemento y nivel; con títulos arriba, unidades "M3"/"Kg." y números como texto.
  - `metrado_arquitectura.xlsx`: muros, tarrajeos, pisos y pintura; con una fila vacía, una cantidad negativa y una partida sin unidad.
  - `metrado_instalaciones.pdf`: tabla de texto con sanitarias y eléctricas.
- **Rev. B** (carpeta `datos_ejemplo/rev_B/`): los mismos archivos con cambios realistas. Por ejemplo, más concreto en columnas, una partida nueva y otra eliminada, para que la comparación muestre algo.
- **`precios.xlsx`:** precios ficticios pero creíbles de Lima, con una partida sin precio a propósito.
- Unas 40–60 partidas en total.

### 6.11 Despliegue

- `render.yaml` con dos servicios web gratuitos desde el mismo repo:
  - `metrados-api` (uvicorn).
  - `metrados-web` (streamlit, con `API_URL` apuntando a la API).
- En Render, `DATABASE_URL` (la cadena de conexión de Neon) se configura como secreto. Nunca se sube al repo.
- El README incluye una guía paso a paso para el usuario: crear la cuenta de Neon, copiar la cadena de conexión, crear la cuenta de Render, conectar GitHub, aplicar el blueprint y pegar el secreto.

### 6.12 Pruebas

- **pytest** para cada módulo del motor, con casos pequeños creados en el propio test:
  - Detección de encabezado con títulos arriba.
  - Sinónimos de columnas.
  - Cada regla de la tabla §6.3.
  - Consolidación con duplicados.
  - Presupuesto con partidas sin precio.
  - Comparación con los cinco estados.
  - El Excel de salida tiene las hojas, los gráficos y los totales correctos (se vuelve a abrir con openpyxl).
  - Lectura del PDF de ejemplo.
- **API** con `TestClient` de FastAPI y SQLite en memoria: procesar, listar, descargar, comparar, semilla y errores 4xx.
- Una prueba de punta a punta procesa `datos_ejemplo/rev_A` y verifica el número de partidas, el total y las observaciones esperadas.
- La página Streamlit se revisa a mano y con capturas para el README. No lleva tests automáticos.

## 7. Qué queda a criterio del constructor

- Los nombres internos, la organización de funciones y los detalles del estilo visual del Excel y de la página.
- La lista exacta de partidas, cantidades y precios de ejemplo (deben ser verosímiles para Lima, 2026).
- La librería para generar el PDF de ejemplo (dependencia solo de desarrollo, por ejemplo `fpdf2` o `reportlab`).
- Usar migraciones (Alembic) o `create_all`. Para este alcance basta `create_all`.
- Cómo mostrar el aviso de "servidor despertando" en la página.
