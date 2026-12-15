# Interfaz en React — Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar la página Streamlit por una interfaz en React + TypeScript, con estilo "panel de oficina técnica", que consuma la API FastAPI que ya existe.

**Architecture:**
- Vite + React 18 + TypeScript en `frontend/`, publicado como sitio estático.
- Un cliente tipado (`src/api.ts`) llama a las mismas rutas que usaba Streamlit.
- La API solo gana CORS.
- Se borran `web/` y `.streamlit/`.

**Tech Stack:** React 18, TypeScript (strict), Vite, React Router, Recharts, Vitest + React Testing Library + jsdom; FastAPI (CORSMiddleware).

**Spec:** `docs/superpowers/specs/2026-12-14-interfaz-react-design.md`. Las funciones que la web debe conservar están en `2026-12-14-procesador-metrados-design.md` §6.5 y `2026-12-14-registro-manual-design.md` §4.6.

## Global Constraints

- Todos los textos de la interfaz en español.
- Números con coma de miles y punto decimal (`1,250.50`); soles como `S/ 1,250.50`.
- Datos ficticios, con el proyecto "Edificio Multifamiliar Demo". Pie de página: "Datos ficticios — proyecto de portafolio". Nunca el nombre de una empresa real.
- Estilo opción A, "panel de oficina técnica":
  - menú lateral fijo, tarjetas de totales, tablas compactas tipo Excel;
  - colores sobrios, contraste AA, CSS propio con variables, sin librería de componentes;
  - debe verse bien desde 1280 px y no romperse en móvil.
- La interfaz **no** calcula valores oficiales. La vista previa del parcial usa la misma regla que `procesador/registro.py` (`medidas_requeridas`). El valor mostrado tras guardar es el que devuelve la API.
- Los errores de la API (`{"detalle": ...}`) se muestran tal cual al usuario.
- La URL de la API sale de `import.meta.env.VITE_API_URL`; por defecto `http://localhost:8000`.
- Commits solo a nombre del usuario: **sin** `Co-Authored-By` ni ninguna atribución.
- Python: `.venv/Scripts/python -m pytest`. Las pruebas de Python siguen en verde: 202, menos las que eliminen las tareas por retirar Streamlit (si hubiera).
- Frontend: `npm run test` (Vitest) y `npm run build`, ambos sin errores ni advertencias de TypeScript.
- No levantar servidores en los puertos 8000, 8501 ni 5173: el controlador los usa. Si una tarea necesita la API, usar el puerto 8010 y detenerla por su PID.

## Review Focus

1. **La API está dormida o tarda (plan gratuito de Render).** La interfaz muestra "Conectando con el servidor…" y reintenta `/salud` durante unos 90 s; no muestra una pantalla en blanco ni un error crudo. → Tarea 2 (`esperarApi` + test con fetch simulado).
2. **Una respuesta de error que no es JSON** (por ejemplo, un 502 del proxy con HTML). Se espera un mensaje en español ("El servidor respondió con un error (502)"), no una excepción de parseo. → Tarea 2 (test del cliente).
3. **Nombre del Excel descargado.** Se toma de `Content-Disposition`, que solo se puede leer si CORS lo expone; si falta, se usa un nombre de respaldo. → Tarea 1 (test CORS expone la cabecera) y Tarea 2 (test del cliente).
4. **El borrador de ejemplo es de solo lectura.** No se muestran los controles de agregar, editar ni borrar, y sí se muestra el aviso. → Tarea 4 (test de render).
5. **Unidades escritas de otra forma** en la vista previa (`M3`, `mt2`, `m.`). Deben dar las mismas medidas que el motor. → Tarea 2 (test de `medidasDe`).

---

### Task 1: CORS en la API y retiro de Streamlit

**Files:**
- Modify: `api/main.py`, `requirements.txt`, `.gitignore` (agregar `frontend/node_modules`, `frontend/dist`)
- Delete: `web/`, `.streamlit/`
- Test: `tests/test_api.py` (agregar)

**Interfaces — Produces:**
- Variable de entorno `CORS_ORIGINS`: lista separada por comas. Si no está, vale `http://localhost:5173`.
- Configuración de `CORSMiddleware`: `allow_origins` = esa lista, `allow_methods=["*"]`, `allow_headers=["*"]`, `expose_headers=["Content-Disposition"]`.

- [ ] **Step 1: Tests que fallan**
  - `test_cors_origen_permitido`: `crear_app` con `monkeypatch.setenv("CORS_ORIGINS", "https://demo.example")`; un `GET /salud` con `Origin: https://demo.example` → la cabecera `access-control-allow-origin` es `https://demo.example`.
  - `test_cors_origen_no_permitido`: `Origin: https://otro.example` → sin `access-control-allow-origin`.
  - `test_cors_expone_content_disposition`: preflight `OPTIONS /versiones/1/excel` con origen permitido → 200, y `GET` con origen permitido → `access-control-expose-headers` contiene `Content-Disposition`.
  - `test_cors_por_defecto_localhost`: sin la variable → `http://localhost:5173` está permitido.
- [ ] **Step 2:** `.venv/Scripts/python -m pytest tests/test_api.py -q -k cors` → FAIL.
- [ ] **Step 3:** Implementar en `crear_app`. La variable se lee al crear la app, no al importar.
- [ ] **Step 4: Retirar Streamlit**
  - Borrar `web/` y `.streamlit/`.
  - Quitar `streamlit` de `requirements.txt`; `httpx` se queda porque lo usa TestClient.
  - Buscar referencias a `web/` o `streamlit` en el código Python y en los tests (`grep -ri streamlit --include=*.py`) y eliminarlas. README y `render.yaml` se tocan en la Tarea 5.
- [ ] **Step 5:** Suite completa de Python → PASS.
- [ ] **Step 6: Commit:** `git commit -m "API: CORS para la interfaz React; se retira Streamlit"`

---

### Task 2: Base del frontend — proyecto, cliente de API, formato, regla de medidas y diseño general

**Files:**
- Create:
  - `frontend/`: Vite React-TS (`package.json`, `tsconfig*.json`, `vite.config.ts`, `index.html`)
  - `frontend/src/main.tsx`, `frontend/src/App.tsx`
  - `frontend/src/api.ts`, `frontend/src/tipos.ts`, `frontend/src/formato.ts`, `frontend/src/medidas.ts`
  - `frontend/src/estilos/base.css`: variables de color, tipografía, tablas, tarjetas, botones
  - `frontend/src/componentes/Layout.tsx`: menú lateral, encabezado y pie
  - `frontend/src/componentes/EstadoApi.tsx`: aviso "Conectando con el servidor…"
  - páginas vacías `frontend/src/paginas/{Procesar,Registrar,Historial}.tsx`
  - `frontend/.env.example` con `VITE_API_URL=http://localhost:8000`
- Test: `frontend/src/__tests__/{api,formato,medidas,layout}.test.ts(x)`

**Dependencias:** `react`, `react-dom`, `react-router-dom`, `recharts`; dev: `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `jsdom`, `typescript`, `vite`, `@vitejs/plugin-react`.

**Scripts de `package.json`:**
- `dev`: vite
- `build`: tsc -b && vite build
- `test`: vitest run
- `preview`: vite preview

**Interfaces — Produces:**
- `tipos.ts`: tipos TS que reflejan exactamente el JSON de la API. Leer `api/esquemas.py`, `procesador/modelos.py` y `api/registro.py` (`_fila_a_json`, catálogo, borradores).
  - `Version` (lista de `/versiones`)
  - `Resultado` (incluye `partidas: PartidaPresupuesto[]`, `observaciones: Observacion[]`, `comparacion: Comparacion | null`, `costo_por_especialidad`)
  - `ItemComparacion`
  - `PartidaCatalogo`
  - `BorradorResumen`
  - `Borrador`, con `filas: FilaRegistro[]`
  - `FilaEntrada`
- `api.ts`:
  - `class ErrorApi extends Error`
  - `esperarApi(opts?: {intentos?: number; pausaMs?: number}): Promise<void>`: por defecto unos 30 intentos cada 3 s sobre `/salud`.
  - Una función por ruta:
    - `procesar(form: {archivos: File[]; precios?: File; nombre: string; compararCon?: number})`
    - `procesarEjemplo()`
    - `versiones()`, `version(id)`
    - `excelVersion(id): Promise<{blob: Blob; nombre: string}>`
    - `comparar(a, b)`, `compararExcel(a, b)`
    - `catalogo()`
    - `borradores()`, `crearBorrador(nombre)`, `borrador(id)`, `borrarBorrador(id)`
    - `agregarFila(id, fila)`, `editarFila(id, filaId, fila)`, `borrarFila(id, filaId)`
    - `excelBorrador(id)`
    - `procesarBorrador(id, form)`
  - Errores:
    - Respuesta no-OK con JSON `{detalle}` → `ErrorApi(detalle)`.
    - No-OK sin JSON → `ErrorApi("El servidor respondió con un error (<status>)")`.
    - Fallo de red → `ErrorApi("No se pudo conectar con el servidor")`.
  - `descargar(blob, nombre)`: helper que crea un enlace temporal.
  - El nombre de descarga sale de `Content-Disposition` (`filename="..."`); si falta, se usa el respaldo `metrado.xlsx`.
- `formato.ts`:
  - `numero(v: number | null | undefined, dec = 2): string`. null o undefined → `""`. `1250.5` → `"1,250.50"`.
  - `soles(v)`: `"S/ 1,250.50"`.
  - `fecha(iso)`: `"14/12/2026 18:40"`.
  - `signo(v)`: prefijo `+` para valores positivos.
- `medidas.ts`:
  - `medidasDe(unidad: string | null): Medida[]`, donde `Medida = "largo" | "ancho" | "alto" | "cantidad"`. Normaliza igual que `procesador/limpieza.py` `_UNIDADES`: minúsculas, sin puntos ni espacios, con los alias m/ml/mt/mts, m2/mt2/mts2/m², m3/mt3/mts3/m³.
  - `parcialPrevio(unidad, fila): number | null`: null si falta una medida o alguna es ≤ 0.
- `Layout`:
  - menú lateral con NavLink a `/procesar`, `/registrar`, `/historial`;
  - `/` redirige a `/procesar`;
  - título "Procesador de Metrados", subtítulo "Edificio Multifamiliar Demo", pie con el texto exacto de los Global Constraints.

- [ ] **Step 1: Crear el proyecto**
  - `npm create vite@latest frontend -- --template react-ts`. Si es interactivo o falla, crear los archivos a mano.
  - Instalar las dependencias.
  - Configurar Vitest con el entorno `jsdom` y un setup con `@testing-library/jest-dom`.
- [ ] **Step 2: Tests que fallan**
  - **formato:** `numero(1250.5) === "1,250.50"`; `numero(null) === ""`; `soles(831808.75) === "S/ 831,808.75"`; `numero(-3) === "-3.00"`.
  - **medidas:**
    - `medidasDe("m³")`, `medidasDe("M3")` y `medidasDe("mt3")` → largo, ancho y alto;
    - `medidasDe("m.")` → largo;
    - `medidasDe("kg")` → cantidad;
    - `parcialPrevio("m³", {veces:12, largo:0.3, ancho:0.5, alto:2.8})` ≈ 5.04;
    - si falta alto → null.
  - **api:** con `fetch` simulado (`vi.stubGlobal`):
    - un 400 con `{"detalle":"Para m³ se necesitan largo, ancho y alto"}` → `ErrorApi` con ese mensaje;
    - un 502 con cuerpo HTML → `"El servidor respondió con un error (502)"`;
    - un rechazo de red → `"No se pudo conectar con el servidor"`;
    - `excelVersion` toma el nombre de `Content-Disposition` y, si la cabecera falta, usa `metrado.xlsx`;
    - `esperarApi({intentos:3, pausaMs:0})` resuelve cuando el tercer intento da 200 y rechaza si los 3 fallan.
  - **layout:** renderizar `App` con MemoryRouter en `/` → se ven los 3 enlaces del menú y el pie exacto; `/` lleva a Procesar.
- [ ] **Step 3:** `npm run test` → FAIL.
- [ ] **Step 4:** Implementar. El diseño visual de la base es la mitad de esta tarea.
  - Paleta sobria: azul petróleo o gris pizarra como color principal, fondos claros, un color de acento para acciones, y colores de estado para error, advertencia, info, aumentó y disminuyó.
  - Tipografía del sistema o una libre servida localmente, sin CDN.
  - Componentes CSS reutilizables: tarjeta, tabla compacta con números alineados a la derecha (`font-variant-numeric: tabular-nums`), botón primario y secundario, insignias de nivel, pestañas, zona de arrastre de archivos.
- [ ] **Step 5:** `npm run test` y `npm run build` → PASS sin advertencias.
- [ ] **Step 6: Commit:** `git commit -m "Frontend React: base, cliente de API y diseño general"`

---

### Task 3: Pantallas Procesar e Historial

**Files:**
- Create:
  - `frontend/src/componentes/VistaResultado.tsx`: tarjetas, gráfico, pestañas y descarga
  - `frontend/src/componentes/TablaComparacion.tsx`
  - `frontend/src/componentes/ZonaArchivos.tsx`
  - `frontend/src/paginas/Procesar.tsx`
  - `frontend/src/paginas/Historial.tsx`
- Test: `frontend/src/__tests__/{resultado,procesar,historial}.test.tsx`

**Interfaces:**
- Consumes: Tarea 2 (`api.ts`, `tipos.ts`, `formato.ts`, estilos).
- Produces: `VistaResultado({resultado}: {resultado: Resultado})`, que reutiliza la Tarea 4.

**Comportamiento (spec §4.2):**
- **VistaResultado**
  - **Cabecera:** nombre y fecha de la versión.
  - **3 tarjetas:**
    - "Costo directo" (soles);
    - "Partidas";
    - "Errores / advertencias", con el formato `"2 / 2"`, contando las observaciones de nivel error y advertencia.
  - **Gráfico de barras** (Recharts): costo por especialidad, en el orden que da la API.
  - **Pestañas:**
    - **Presupuesto:** tabla con especialidad, código, descripción, unidad, cantidad, P.U., parcial y fila de total.
    - **Observaciones:** nivel con insignia de color, archivo, ubicación y mensaje. Filtro por nivel.
    - **Comparación:** solo si `comparacion` no es null. Muestra el resumen "Total anterior → nuevo, diferencia y %", y una tabla de ítems con estado, flecha y color.
  - **Botón "Descargar Excel".**
- **Procesar**
  - Una tarjeta "Probar con archivos de ejemplo" con su botón.
  - Un formulario:
    - ZonaArchivos para arrastrar o elegir .xlsx/.pdf, hasta 10 y 5 MB cada uno, avisando en la interfaz antes de enviar;
    - "Lista de precios": de ejemplo o subir mi Excel;
    - nombre de la versión (obligatorio);
    - "Comparar con", un select de versiones;
    - el botón Procesar.
  - Mientras procesa, un estado de carga. Debajo, VistaResultado.
- **Historial**
  - Tabla de versiones (nombre, fecha, partidas, costo) con acciones "Ver" y "Excel".
  - Bloque "Comparar versiones" con un select A, un select B, el botón "Comparar" y el botón "Excel de comparación". Por defecto, las 2 versiones de ejemplo sembradas: "Entrega 1 – planos rev. A" y "Entrega 2 – planos rev. B".
  - "Ver" muestra VistaResultado de esa versión.

- [ ] **Step 1: Tests que fallan.** Usan fetch o funciones de `api.ts` simuladas y datos de muestra pequeños.
  - **resultado:** con un Resultado de 2 partidas, 1 error y 1 advertencia → se ven "S/ …", "2" y "1 / 1". La pestaña Observaciones lista las 2. Sin comparación → no aparece la pestaña Comparación.
  - **procesar:** clic en "Probar con archivos de ejemplo" → llama a `procesarEjemplo` y muestra el costo. Enviar sin nombre → mensaje "El nombre de la versión es obligatorio" y no llama a la API. Un error de la API se muestra tal cual.
  - **historial:** lista las versiones. Comparar A y B llama a `comparar(a, b)` y muestra la tabla.
- [ ] **Steps 2–4:** FAIL → implementar → PASS (`npm run test` y `npm run build`).
- [ ] **Step 5: Commit:** `git commit -m "Frontend: pantallas Procesar e Historial"`

---

### Task 4: Pantalla Registrar metrado

**Files:**
- Create:
  - `frontend/src/paginas/Registrar.tsx`
  - `frontend/src/componentes/ListaBorradores.tsx`
  - `frontend/src/componentes/TablaFilas.tsx`: edición en la misma fila
  - `frontend/src/componentes/FilaNueva.tsx`: buscador de partida y solo las medidas necesarias
  - `frontend/src/componentes/BuscadorPartida.tsx`
- Test: `frontend/src/__tests__/registrar.test.tsx`

**Interfaces:**
- Consumes:
  - Tarea 2: `api.ts`, `medidasDe`, `parcialPrevio`, `formato.ts`.
  - Tarea 3: `VistaResultado`.

**Comportamiento (spec §4.2):**
- **Columna izquierda: lista de borradores**
  - Cada borrador muestra nombre, n° de filas y la etiqueta "Ejemplo" si corresponde.
  - Botón "Nuevo borrador" (pide el nombre). El borrador creado queda seleccionado.
  - Botón para borrar un borrador que no sea de ejemplo, con confirmación.
- **Columna derecha**
  - **Encabezado:** nombre del borrador.
  - **Aviso del ejemplo:** "Este borrador es un ejemplo y no se puede modificar. Cree un borrador nuevo para registrar filas. Sí puede procesarlo y descargarlo."
  - **Tabla de filas:**
    - Columnas: especialidad, código, descripción, elemento, veces, largo, ancho, alto, cantidad, parcial y unidad. Las celdas vacías se dejan en blanco.
    - Botones Editar y Borrar.
    - Editar convierte la fila en campos: elemento, veces y solo las medidas de su unidad. Guardar o Cancelar.
  - **Fila nueva (`FilaNueva`):**
    - `BuscadorPartida` filtra por código o descripción y agrupa por especialidad en el orden Estructuras, Arquitectura, Instalaciones.
    - Después vienen elemento, veces (1 por defecto) y los campos de `medidasDe(unidad)`.
    - El parcial previo se muestra en vivo con `parcialPrevio`.
    - El botón "Agregar".
    - Si la API responde 400, el mensaje se muestra y los valores escritos se conservan. Si responde bien, el formulario se limpia.
  - **Subtotal por partida:** agrupado por código, con descripción, unidad y subtotal.
  - **Acciones:**
    - "Descargar Excel".
    - "Procesar este metrado": pide el nombre de la versión (obligatorio) y "Comparar con", y permite agregar archivos opcionales con ZonaArchivos. Llama a `procesarBorrador` y muestra VistaResultado.
  - **En el borrador de ejemplo:** no se muestran FilaNueva ni los botones Editar/Borrar (Review Focus 4).
  - **Regla visible:** "m → largo; m² → largo × ancho; m³ → largo × ancho × alto; otras unidades → cantidad".

- [ ] **Step 1: Tests que fallan.** Usan `api.ts` simulado.
  - **Borrador de ejemplo seleccionado:** se ve el aviso, y no hay botón "Agregar" ni "Editar".
  - **Borrador de visitante:**
    - elegir una partida en m³ → aparecen Largo, Ancho y Alto y no aparece Cantidad;
    - escribir 12 × 0.3 × 0.5 × 2.8 → la vista previa muestra "5.04";
    - Agregar → llama a `agregarFila` con `{codigo, elemento, veces:12, largo:0.3, ancho:0.5, alto:2.8}`.
  - **Error de la API en Agregar:** se muestra el mensaje y el campo Elemento conserva su texto.
  - **Partida en kg:** solo aparece Cantidad.
  - **Editar → Guardar:** llama a `editarFila`.
  - **Borrar:** llama a `borrarFila`.
- [ ] **Steps 2–4:** FAIL → implementar → PASS (`npm run test` y `npm run build`).
- [ ] **Step 5: Commit:** `git commit -m "Frontend: pantalla Registrar metrado"`

---

### Task 5: Publicación, README y capturas (controlador)

- [ ] **`render.yaml`:**
  - Reemplazar `metrados-web` por un sitio estático:
    ```yaml
    type: web, runtime: static, rootDir: frontend,
    buildCommand: npm ci && npm run build, staticPublishPath: dist,
    envVars: VITE_API_URL sync:false,
    routes: rewrite /* → /index.html
    ```
  - Agregar `CORS_ORIGINS` (`sync:false`) a `metrados-api`.
- [ ] **`.claude/launch.json`** (local, ignorado por git): reemplazar "web" por "frontend" (`npm run dev` en `frontend/`, puerto 5173).
- [ ] **README:**
  - **Stack:** React + TypeScript + Vite en vez de Streamlit.
  - **Arquitectura:** el diagrama y el texto.
  - **Cómo usarlo en local:** `cd frontend && npm install && npm run dev`.
  - **Cómo publicarlo:** sitio estático, `VITE_API_URL` y `CORS_ORIGINS`.
  - **Tests:** pytest y `npm run test`.
  - **Capturas nuevas:** `procesar.png`, `resultado.png`, `comparacion.png`, `historial.png` y `registro.png`, tomadas de la interfaz React.
- [ ] Verificación en el navegador del flujo completo de las 3 secciones contra la API local.
- [ ] Suites completas en verde (pytest y Vitest) y `npm run build` limpio.
- [ ] **Commit:** `git commit -m "README y Render: interfaz React"`
