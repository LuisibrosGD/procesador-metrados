# Interfaz en React — Diseño

Fecha: 2026-12-14 · Estado: propuesto (el usuario eligió la opción A; falta aprobar este documento)
Reemplaza: la página Streamlit (`web/`) de `2026-12-14-procesador-metrados-design.md` §6.5 y `2026-12-14-registro-manual-design.md` §4.6.

## 1. Intención y porqué

El usuario considera "horrible" la interfaz en Streamlit. Es el proyecto de portafolio para una práctica en oficina técnica, y la oferta pide **JS/TS y HTML/CSS**. Una interfaz propia en React + TypeScript:
- se ve profesional a primera vista;
- demuestra las tecnologías que piden.

El motor y la API no cambian; solo se reemplaza la capa de presentación.

## 2. Metas, no-metas y anti-metas

**Metas**
- Las mismas tres secciones de hoy (Procesar, Registrar metrado, Historial), con el estilo **"panel de oficina técnica"** (opción A elegida por el usuario):
  - menú lateral;
  - tarjetas de totales;
  - tablas compactas tipo Excel;
  - colores sobrios.
- Mantener todas las funciones actuales de la web.
  - **Procesar:** con ejemplo, subir archivos, lista de precios propia, nombre, comparar con.
  - **Resultado:** totales, gráfico por especialidad, presupuesto, observaciones, comparación y descarga de Excel.
  - **Registrar metrado:**
    - borradores: crear, elegir y borrar los de visitantes;
    - filas: agregar, editar y borrar, con solo las medidas que pide la unidad y el parcial en vivo;
    - el ejemplo de solo lectura, el Excel y procesar.
  - **Historial:** lista de versiones, comparar A con B, descargas.
- Publicación gratuita en Render como **sitio estático**.

**No-metas**
- Cambiar el motor, las reglas o las rutas de la API, salvo agregar CORS.
- Cuentas de usuario.
- Modo oscuro.
- Versión móvil completa. Debe verse bien desde 1280 px y ser usable en tablet; en teléfono basta con que no se rompa.

**Anti-metas**
- Que la interfaz calcule algo distinto de la API. El parcial "en vivo" es solo una vista previa, y el valor que vale es el que devuelve la API.
- Que se vea como una plantilla genérica: debe tener identidad propia y sobria.
- Perder mensajes de error en español de la API: se muestran tal cual.

## 3. Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| Mejorar Streamlit con CSS | Rápido | Sigue viéndose "Streamlit"; no muestra JS/TS |
| **React + TypeScript + Vite (sitio estático)** | Control total del diseño; muestra JS/TS/HTML/CSS; hosting estático gratis y sin "dormirse" | Más código; hay que agregar CORS |
| Next.js | Popular | Necesita servidor o adaptación; demasiado para 3 pantallas |

**Elegido: React + TypeScript + Vite.** Lo propuso el asistente y el usuario lo aceptó al pedir "mudarnos a React".

## 4. Diseño

### 4.1 Estructura
- Carpeta nueva `frontend/`:
  - Vite + React 18 + TypeScript (estricto) y React Router;
  - CSS propio con variables, sin framework de componentes, para que el estilo sea propio y se note el manejo de CSS;
  - gráficos con Recharts.
- `frontend/src/api.ts`: un cliente tipado para todas las rutas; lee la URL base de `VITE_API_URL` y muestra el `detalle` de los errores.
- Se retira Streamlit:
  - se borran `web/` y `.streamlit/`;
  - se quitan `streamlit` y `altair` (si está) de `requirements.txt`;
  - `httpx` se queda si lo usan los tests.

### 4.2 Pantallas (opción A)
- **Diseño general:**
  - menú lateral fijo con el nombre del proyecto ("Edificio Multifamiliar Demo") y las 3 secciones;
  - zona principal con título y acciones;
  - pie "Datos ficticios — proyecto de portafolio".
  - Mientras la API "despierta" (plan gratuito), se muestra un aviso con reintentos, como hoy.
- **Procesar:**
  - zona para arrastrar los archivos;
  - botón "Probar con archivos de ejemplo";
  - lista de precios: la de ejemplo o la propia;
  - nombre de la versión y "Comparar con".
  - El resultado se muestra con:
    - 3 tarjetas (costo directo, partidas, errores/advertencias);
    - un gráfico de barras por especialidad;
    - pestañas Presupuesto, Observaciones (con color por nivel) y Comparación (con flechas y colores por estado);
    - el botón "Descargar Excel".
- **Registrar metrado:**
  - **Columna izquierda:** lista de borradores con nombre y n° de filas, botón "Nuevo borrador" y marca "Ejemplo".
  - **Columna derecha, arriba:** la tabla de filas (especialidad, código, descripción, elemento, veces, medidas, parcial). Se edita en la misma fila con "Editar → Guardar/Cancelar", y cada fila tiene un botón para borrar.
  - **Columna derecha, al final:** una fila nueva. Primero se elige la partida, con un buscador por código o descripción agrupado por especialidad. Después aparecen solo las medidas que pide su unidad, y el parcial se ve mientras se escribe.
  - **Debajo:** subtotal por partida y los botones "Descargar Excel" y "Procesar este metrado". "Procesar este metrado" pide el nombre y "Comparar con", y opcionalmente archivos; el resultado usa el mismo componente que Procesar.
  - **Borrador de ejemplo:** sin controles de edición y con un aviso.
- **Historial:**
  - tabla de versiones con fecha, partidas y costo;
  - selector "Comparar A con B", que muestra la comparación y su Excel;
  - descarga por versión.
- **Formato de números:** coma de miles y punto decimal (`1,250.50`), "S/" para soles.

### 4.3 API
- Agregar `CORSMiddleware` en `api/main.py`:
  - orígenes permitidos desde la variable `CORS_ORIGINS`, separados por comas;
  - por defecto `http://localhost:5173`;
  - debe exponer `Content-Disposition` para leer el nombre del Excel.
- Pruebas: que el origen permitido recibe la cabecera y que otro origen no.

### 4.4 Publicación
- `render.yaml`:
  - se reemplaza el servicio `metrados-web` (Streamlit) por un **static site** con build `npm ci && npm run build` en `frontend/` y publicación de `frontend/dist`;
  - `VITE_API_URL` es `sync:false`;
  - se agrega una regla de reescritura `/* → /index.html` para las rutas de React;
  - `metrados-api` recibe `CORS_ORIGINS` (`sync:false`).
- El README actualiza "Cómo publicarlo", "Arquitectura", "Stack", "Cómo usarlo en local" (`npm install`, `npm run dev`) y las capturas.

### 4.5 Pruebas
- Vitest + React Testing Library:
  - formato de números;
  - regla de medidas por unidad;
  - cliente de API con fetch simulado (incluye el error con `detalle`);
  - render de las pantallas con datos de ejemplo simulados;
  - ocultar la edición en el borrador de ejemplo.
- `npm run build` sin errores de TypeScript.
- Las pruebas de Python siguen en verde.
- Revisión en el navegador por el controlador: el flujo completo de las 3 secciones contra la API local.

## 5. Qué queda a criterio del constructor
- La paleta exacta, la tipografía y los iconos: sobrios, legibles, con contraste AA. Se seguirá la skill **frontend-design** si el usuario la instala.
- La organización interna de componentes y los nombres.
- El detalle de animaciones: mínimas.
