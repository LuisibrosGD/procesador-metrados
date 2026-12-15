/**
 * En Render (define `RENDER`), publicar sin `VITE_API_URL` dejaría un sitio que busca la API en
 * `localhost`: mejor que la construcción falle. En local se usa `localhost` y se avisa en consola.
 */
export function comprobarUrlApi(env: Record<string, string | undefined>): void {
  if (env.RENDER && !env.VITE_API_URL?.trim()) {
    throw new Error("Falta VITE_API_URL: pegue en Render la URL pública de la API.");
  }
}
