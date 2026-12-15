# Procesador de Metrados — Python + FastAPI + React

Una herramienta para la oficina técnica de una obra: recibe los **metrados** que entregan las especialidades (en Excel y PDF) o que se **registran a mano** en la misma web, los limpia, los revisa, los suma, calcula el **presupuesto** y muestra qué cambió respecto a la entrega anterior. El resultado sale como un Excel con formato y gráficos, listo para revisar.

> **Demo:** (se agrega al publicar en Render)
>
> La demo usa datos ficticios del "Edificio Multifamiliar Demo". La primera visita tarda 30–60 segundos porque el plan gratuito "se duerme" cuando nadie lo usa.

![Pantalla para procesar archivos](docs/capturas/procesar.png)

## El problema

Dos palabras que se usan mucho en este proyecto:

- **Metrado:** la cuantificación de cada trabajo de la obra: cuántos m³ de concreto, kg de acero, m² de encofrado, etc.
- **Partida:** cada trabajo (ítem) del presupuesto, por ejemplo "Concreto en columnas f'c=210 kg/cm²".

Cada especialidad (arquitectura, estructuras, instalaciones) entrega su metrado en su propio archivo, con su propio formato. Para sacar el presupuesto de cada entrega, alguien de la oficina técnica tenía que hacer esto a mano:

- Abrir cada archivo (algunos son PDF) y copiar los datos a un solo Excel.
- Arreglar unidades escritas de distintas formas (`m3`, `M3`, `mt3`, `m³`) y números guardados como texto.
- Sumar las partidas repetidas y revisar que los parciales cuadren con el total.
- Buscar el precio de cada partida y multiplicar por la cantidad.
- Comparar con la entrega anterior para saber qué subió, qué bajó y qué cambió de costo.

Eso toma **~2 horas por entrega** y es fácil equivocarse al copiar o dejar un cambio sin ver.

## La solución

| Función | Detalle |
|---|---|
| **Lectura de Excel y PDF** | Acepta hasta 10 archivos `.xlsx` o `.pdf` a la vez. Encuentra solo la fila de encabezados, aunque haya títulos encima y las columnas se llamen distinto. |
| **Limpieza** | Unifica unidades (`m3`, `mt3`, `m³` → `m³`), convierte números escritos como texto y quita espacios y tildes sobrantes. Cada arreglo queda anotado. |
| **Validaciones** | Avisa de partidas sin cantidad, cantidades negativas o en cero, unidades desconocidas y totales que no coinciden con la suma de sus parciales. |
| **Consolidación** | Suma las partidas repetidas entre archivos y deja una sola lista. |
| **Presupuesto** | Cruza cada partida con la lista de precios y calcula el costo directo (cantidad × precio unitario). |
| **Comparación entre versiones** | Marca cada partida como nueva, eliminada, aumentó, disminuyó o sin cambio, con la diferencia de cantidad y de costo. |
| **Registro manual** | Sección *Registrar metrado*: se elige la partida de un catálogo y se anotan elemento, N° de veces y medidas; el programa calcula el parcial según la unidad (m → largo, m² → largo × ancho, m³ → largo × ancho × alto, otras → cantidad). El trabajo se guarda como borrador, se procesa con el mismo motor (solo o junto con Excel/PDF) y se exporta a un Excel en el mismo formato que el programa lee. |
| **Historial** | Cada proceso queda guardado; se puede volver a abrir, descargar o comparar. |
| **Excel de salida** | Libro con 5 hojas, formato y gráficos (ver abajo). |

### Dónde está la automatización

| Tarea | A mano | Automático |
|---|---|---|
| Juntar los archivos de cada especialidad | Abrir uno por uno y copiar | Se suben todos juntos |
| Leer PDF | Transcribir las tablas | Se leen las tablas del PDF |
| Metrar a mano (veces × largo × ancho × alto) | Calculadora y fórmulas en una hoja suelta | Se anotan las medidas y el parcial sale solo; las medidas que no corresponden a la unidad se rechazan |
| Unificar unidades y números | Corregir celda por celda | Se corrigen y se anota cada cambio |
| Revisar errores | Depende de la atención de quien revisa | Cada problema sale en la hoja *Observaciones* con su archivo y fila |
| Sumar partidas repetidas | Fórmulas y filtros | Consolidación automática |
| Calcular el costo | Buscar precios y multiplicar | Cruce automático con la lista de precios |
| Comparar con la entrega anterior | Revisar dos Excel lado a lado | Tabla de cambios con colores y gráfico |
| Armar el informe | Dar formato y hacer gráficos | Excel con formato y gráficos |
| **Tiempo por entrega** | **~2 horas** | **menos de 1 minuto** |

**Impacto estimado:** de ~2 horas a menos de 1 minuto por entrega, sin errores de copia, y con los cambios entre versiones visibles al instante.

### Qué se ve

![Resultado del procesamiento](docs/capturas/resultado.png)

![Comparación entre versiones](docs/capturas/comparacion.png)

![Historial de versiones](docs/capturas/historial.png)

![Registro manual de metrados](docs/capturas/registro.png)

### El Excel que se descarga

| Hoja | Contenido |
|---|---|
| **Resumen** | Datos de la versión y totales, con 2 gráficos. |
| **Presupuesto** | Cada partida con su cantidad, precio unitario y costo directo. |
| **Metrado consolidado** | La lista final de partidas, ya sumadas, con el número de filas de origen de cada una. |
| **Observaciones** | Todo lo que el programa encontró, con colores por nivel (info, advertencia, error). |
| **Comparación** | Solo si se comparó con otra versión: cambios por partida, con un gráfico. |

### Ejemplo con los datos de prueba

- **Revisión A:** 51 partidas consolidadas, costo directo **S/ 831,808.75**. Observaciones: 46 informativas, 2 advertencias y 2 errores.
- **Revisión B comparada con A:** 1 partida nueva, 1 eliminada, 1 que aumentó (concreto en columnas, +12 m³) y 1 que disminuyó. El costo directo sube **S/ 5,731.60 (+0.69 %)**.

## Arquitectura

```
┌──── frontend/ (React + TypeScript) ──────┐
│  Sitio estático: subir archivos,         │
│  registrar metrado, ver resultado,       │
│  historial y comparación                 │
└────────────────────┬─────────────────────┘
                     │ HTTP (fetch, con CORS)
┌────────────────────▼─────────────────────┐        ┌────────── cli.py ──────────┐
│  api/ (FastAPI + SQLAlchemy)             │        │  Comando de terminal:      │
│  Rutas, límites, historial en base       │        │  carpeta → Excel           │
│  (SQLite local / Postgres en Neon)       │        └─────────────┬──────────────┘
└────────────────────┬─────────────────────┘                      │
                     │ llama a                                    │ llama a
┌────────────────────▼────────────────────────────────────────────▼──┐
│  procesador/  (motor en Python puro, sin web)                      │
│  lectura_excel · lectura_pdf · lectura_tabla · limpieza            │
│  consolidacion · presupuesto · comparacion · salida_excel · pipeline│
│  registro · exportar_registro                                      │
└────────────────────────────────────────────────────────────────────┘
```

- **Un solo motor.** La API y el comando de terminal usan el mismo código de `procesador/`, así que dan los mismos resultados.
- **El motor no sabe de web ni de bases de datos.** Recibe los archivos como bytes y devuelve un resultado; por eso es fácil de probar.
- **La interfaz solo habla con la API** por HTTP y no calcula valores oficiales: el parcial que se ve al escribir es una vista previa; el que vale es el que devuelve la API.
- **CORS:** la API solo responde a las direcciones web indicadas en `CORS_ORIGINS` (por defecto, `http://localhost:5173`).
- **Rutas de la API:** `GET /salud`, `POST /procesar`, `POST /procesar-ejemplo`, `GET /versiones`, `GET /versiones/{id}`, `GET /versiones/{id}/excel`, `GET /comparar`; y para el registro manual: `GET /catalogo`, `GET|POST /borradores`, `GET|DELETE /borradores/{id}`, `POST /borradores/{id}/filas`, `PUT|DELETE /borradores/{id}/filas/{fila_id}`, `GET /borradores/{id}/excel`, `POST /borradores/{id}/procesar`. La documentación interactiva queda en `/docs`.
- **Límites:** 5 MB por archivo, 10 archivos por proceso, solo `.xlsx` y `.pdf`, y como máximo 50 versiones de visitantes guardadas. En el registro manual: 200 filas por borrador, 30 borradores de visitantes y elemento de hasta 200 caracteres; el borrador de ejemplo es de solo lectura.

## Stack

- **Interfaz:** TypeScript · React 18 · Vite · React Router · Recharts · CSS propio (sin librería de componentes) · Vitest · React Testing Library
- **Motor y API:** Python 3.13 · pandas · openpyxl · pdfplumber · FastAPI · SQLAlchemy 2 · SQLite / PostgreSQL (psycopg 3) · pytest · httpx (en los tests) · fpdf2 (solo para generar los PDF de ejemplo)

## Cómo usarlo en local

Requisitos: Python 3.13 y Node.js 22.12 o superior.

```bash
# 1. Entorno virtual e instalación
py -3.13 -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt

# 2. (Opcional) Regenerar los archivos de ejemplo; ya vienen versionados en datos_ejemplo/
.venv/Scripts/python scripts/generar_ejemplos.py

# 3. Levantar la API  → http://localhost:8000/docs
.venv/Scripts/python -m uvicorn api.main:app --port 8000

# 4. En otra terminal, levantar la web  → http://localhost:5173
npm --prefix frontend install
npm --prefix frontend run dev

# 5. Sin web: procesar una carpeta desde la terminal
.venv/Scripts/python cli.py datos_ejemplo/rev_A --nombre "Rev A"
```

(En Mac o Linux, cambia `.venv/Scripts/python` por `.venv/bin/python`.)

**Atajo en Windows:** después de instalar (paso 1), haz doble clic en `iniciar.bat`. Abre la API y la web en dos ventanas y luego el navegador en `http://localhost:5173`. Para apagar la app, cierra esas dos ventanas.

Sin configurar nada, la API guarda el historial en un archivo local `historial.db` (SQLite) y la web busca la API en `http://localhost:8000`. Para usar otra dirección, copia `frontend/.env.example` como `frontend/.env` y cambia `VITE_API_URL`.

### Tests

Hay 324 pruebas automáticas: 211 del motor y la API, y 113 de la interfaz.

```bash
.venv/Scripts/python -m pytest -q
```

```bash
npm --prefix frontend run test
npm --prefix frontend run build
```

### Comando de terminal

Opciones:

| Opción | Para qué sirve |
|---|---|
| `carpeta` | Carpeta con los `.xlsx` y `.pdf` de metrados (obligatorio). |
| `--precios` | Excel con la lista de precios. Si no se da, usa la de ejemplo. |
| `--salida` | Ruta del Excel de salida. Por defecto, la carpeta `salida/`. |
| `--comparar-con` | Excel de salida de una versión anterior, para comparar. |
| `--nombre` | Nombre de la versión. Por defecto, el nombre de la carpeta. |

Ejemplo de comparación (rev B contra rev A):

```bash
.venv/Scripts/python cli.py datos_ejemplo/rev_A --nombre "Rev A" --salida salida/rev_A.xlsx
.venv/Scripts/python cli.py datos_ejemplo/rev_B --nombre "Rev B" --comparar-con salida/rev_A.xlsx
```

## Formato de los archivos de entrada

No hace falta un formato exacto. El programa busca la fila de encabezados en las primeras 20 filas, sin importar mayúsculas, tildes ni puntos finales.

**Archivos de metrados (`.xlsx` o `.pdf`)** — una tabla por hoja (o por página en PDF) con estas columnas:

| Dato | Nombres aceptados |
|---|---|
| Código | `Item`, `Código`, `Partida` (si no hay otra columna de código) |
| Descripción | `Descripción`, o `Partida` cuando ya hay una columna `Item` o `Código` |
| Unidad | `Und`, `Unidad` |
| Cantidad | `Total`, `Metrado`, `Cantidad`, `Parcial` |

- Debajo de una partida pueden ir filas de **detalle** (parciales por piso o por eje); el programa las suma y compara con el total.
- La **especialidad** se toma de una fila `Especialidad: ...` sobre la tabla o, si no está, del nombre del archivo (`metrado_estructuras.xlsx` → "Estructuras").
- Unidades reconocidas: `m³`, `m²`, `m`, `kg`, `und`, `glb`, `pto` (y variantes como `m3`, `mt2`, `ml`, `kgs`, `pza`, `gl`).
- Las celdas con fórmula sin valor guardado se anotan como "sin cantidad" en lugar de romper el proceso. Un archivo dañado se anota como error y se siguen procesando los demás.

**Lista de precios (`.xlsx`, opcional)** — columnas `Código` (o `Item`), `Descripción`, `Unidad` (o `Und`) y una columna que empiece con `Precio` (o `P.U.`). Si no se sube una, se usa la lista de ejemplo.

## Cómo publicarlo

El proyecto incluye `render.yaml`, que le dice a Render cómo crear los dos servicios: `metrados-api` (la API en Python) y `metrados-web` (la interfaz, como **sitio estático**). La base de datos del historial va en Neon (Postgres gratuito), porque el disco de Render gratuito se borra.

1. **Sube el repositorio a GitHub.** Puede ser privado: Render puede leer repositorios privados una vez que conectes tu cuenta de GitHub.
2. **Crea una cuenta gratuita en [Neon](https://neon.tech)** y un proyecto. Copia la cadena de conexión (empieza con `postgresql://…`).
3. **Crea una cuenta gratuita en [Render](https://render.com)**, conecta GitHub, elige **New → Blueprint** y selecciona el repositorio. Render pide las tres variables al crear el Blueprint: llena solo `DATABASE_URL` y deja `VITE_API_URL` y `CORS_ORIGINS` vacías por ahora, porque todavía no conoces las direcciones.
4. **Primero la API.** Pega en `DATABASE_URL` de `metrados-api` la cadena de Neon y espera a que se publique. Copia su dirección, con la forma `https://metrados-api-xxxx.onrender.com`.
5. **Después la web.** En `metrados-web`, pega esa dirección en `VITE_API_URL` y despliega (**Manual Deploy**). La dirección queda grabada al construir el sitio, así que si la cambias hay que volver a desplegar. Si la primera construcción falla con «Falta VITE_API_URL», es por esto.
6. **Por último, autoriza la web en la API.** Copia la dirección de `metrados-web` (`https://metrados-web-xxxx.onrender.com`) en `CORS_ORIGINS` de `metrados-api`, guarda y vuelve a desplegar la API (**Manual Deploy**) para que tome el cambio. Sin este paso la web muestra «No se pudo conectar con el servidor».
7. **Abre la web** y pulsa **"Probar con archivos de ejemplo"**. La primera vez tarda 30–60 segundos, porque el plan gratuito "duerme" la API cuando nadie la usa (la web estática carga al instante).

Después, copia la URL de la web en la línea **Demo** de este README. No subas nunca la cadena de Neon al repositorio: solo va en el panel de Render.

## Limitaciones

- **Sin OCR:** solo lee PDF con texto seleccionable, no PDF escaneados (imágenes).
- **Solo costo directo:** no calcula gastos generales, utilidad ni IGV.
- **Render gratuito "se duerme":** la primera consulta a la API tras un rato sin uso tarda 30–60 segundos.
- **Tamaño de las hojas:** se leen hasta 5,000 filas y 50 columnas por hoja, y hasta 50 páginas por PDF; lo que sobra se avisa en las observaciones.
- **Historial limitado:** las versiones de visitantes se podan a 50 como máximo, y los borradores de visitantes a 30.
- **Registro manual con catálogo fijo:** solo se pueden registrar partidas de la lista de precios de ejemplo, con la regla veces × largo × ancho × alto (sin fórmulas libres).
- **No reemplaza la revisión del ingeniero:** señala problemas y cambios, pero la decisión es de la persona.

## Datos ficticios

Todos los datos son inventados: el proyecto "Edificio Multifamiliar Demo", sus partidas, cantidades y precios. No pertenecen a ninguna empresa ni obra real.

## Cómo se hizo

Desarrollé este proyecto con la ayuda de un asistente de IA (Claude). Yo definí el problema, los requisitos y las reglas del oficio: qué es un metrado, qué errores traen normalmente los archivos y cómo se lee un presupuesto. Revisé y probé el resultado. El diseño y el plan están documentados en `docs/superpowers/` (especificación y plan), y el proyecto tiene pruebas automáticas.
