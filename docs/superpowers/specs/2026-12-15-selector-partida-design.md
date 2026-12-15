# Selector de partida en ventana — diseño corto

**Fecha:** 2026-12-15 · **Aprobado por el usuario en el chat.**

## Por qué
En "Registrar metrado", la partida se elige en una lista `<select size=8>` apretada, con un buscador aparte. Hay que recorrer la lista una por una y la lectura es pobre (código, descripción y unidad en una sola línea). El usuario pidió "una ventana para buscar y elegir" aplicando buenas prácticas de UI/UX.

## Enfoques considerados
1. **Ventana (modal) de búsqueda tipo paleta de comandos** — elegido: mucho espacio para leer, búsqueda en vivo, teclado completo y no ensucia el formulario.
2. Lista desplegable con autocompletar dentro del formulario: más compacta, pero con poco espacio para 40+ partidas agrupadas.
3. Mantener el `<select>` y mejorar estilos: no resuelve la búsqueda una por una.

## Diseño
- En el formulario, el campo **Partida** es un botón "Elegir partida…" (atajo Ctrl+K). Una vez elegida, muestra `código · descripción · unidad` y un botón **Cambiar partida**.
- La ventana "Elegir partida" contiene:
  - Un buscador. Busca por palabras sueltas, sin importar tildes ni mayúsculas: cada palabra debe aparecer en el código o la descripción ("concreto col" encuentra "Concreto … en columnas"). Lo encontrado sale resaltado.
  - Botones por especialidad: Todas / Estructuras / Arquitectura / Instalaciones (solo las que existen en el catálogo).
  - La lista agrupada por especialidad, con columnas alineadas: código, descripción y unidad. Arriba va el grupo "Usadas en este borrador" (hasta 5, la más reciente primero), solo cuando no hay búsqueda y el filtro es "Todas".
  - Un pie con la ayuda de teclado (↑↓ moverse · Enter elegir · Esc cerrar) y el contador "N de M partidas".
  - Si no hay resultados: "No hay partidas que coincidan con «…»".
- Teclado: ↑/↓/Inicio/Fin mueven la opción activa, Enter elige y Esc cierra. Tab queda atrapado dentro de la ventana. Al cerrar, el foco vuelve al botón. Al elegir, el foco pasa al campo **Elemento**.
- Accesibilidad: `role="dialog"` + `aria-modal`, buscador `role="combobox"` con `aria-activedescendant` y lista `role="listbox"`/`option`.
- Clic fuera de la ventana la cierra. Mientras está abierta, la página de fondo no se desplaza.
- En pantallas de 640 px o menos, la ventana ocupa toda la pantalla.

## Restricciones
Sin librerías nuevas. Mismo estilo y variables CSS de `base.css`, con foco visible usando `--foco`. Reemplaza `BuscadorPartida.tsx` por `SelectorPartida.tsx`. La API no cambia.
