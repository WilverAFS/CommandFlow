# Branding CommandFlow

Logo: casa con `>_` dentro (casa inteligente con consola), estilo neón futurista.

Colores: `#FF8000` naranja, `#1040F9` azul, `#E6E6E6` gris claro, `#1A1A1A` casi negro.

Modo oscuro: fondo `#1A1A1A`, texto `#E6E6E6`. Modo claro: fondo `#E6E6E6`, texto `#1A1A1A`.

En ambos, naranja como acento principal y azul como secundario, con glow neón.

## Archivos

| Archivo | Uso |
| --- | --- |
| `logo.svg` | Logo maestro, fondo transparente. |
| `favicon.ico` | Favicon multi-tamaño (16/32/48), fondo transparente. |
| `icon-192.png` | Icono PWA 192×192, fondo transparente. |
| `icon-512.png` | Icono PWA 512×512, fondo transparente. |
| `icon-maskable-512.png` | Icono maskable 512×512, fondo sólido `#1A1A1A`, logo al 80%. |
| `apple-touch-icon.png` | Icono iOS 180×180, fondo sólido `#1A1A1A`. |
| `manifest.webmanifest` | Manifiesto PWA. |
| `render.py` | Regenera todos los PNG/ICO desde la geometría de `logo.svg`. |

## Integración (frontend/public/)

Copiar todos los archivos a `frontend/public/`. `logo.svg` reemplaza al
`favicon.svg` de Vite (el enlace `<link rel="icon" href="/favicon.svg">` ya
existe en `index.html`).

En el `<head>` de `index.html`, agregar:

```html
<link rel="apple-touch-icon" href="/apple-touch-icon.png" />
<link rel="manifest" href="/manifest.webmanifest" />
<meta name="theme-color" content="#1A1A1A" />
```

## Glow neón (CSS)

El SVG es plano; el efecto neón se aplica con CSS:

```css
.logo-neon {
  filter: drop-shadow(0 0 6px rgba(255, 128, 0, 0.8))
          drop-shadow(0 0 18px rgba(16, 64, 249, 0.45));
}
```

## Estado en develop (issue #9)

`manifest.webmanifest` y este documento ya están en `develop` desde este
issue. El `favicon.svg` de `frontend/public/` es una recreación original
del logo (casa naranja con `>_` azul, fondo transparente) hecha para
este PR: el archivo de Wilver que vive en `feature/frontend` no se pudo
transferir por la API de GitHub, que solo acepta archivos de texto.

Los iconos binarios (`favicon.ico`, `icon-192.png`, `icon-512.png`,
`icon-maskable-512.png`, `apple-touch-icon.png`) YA existen en
`feature/frontend/frontend/public/`, pero no se pudieron subir en este
PR por la misma razón (la API usada no admite binarios). Hay que
copiarlos a `frontend/public/` por la web de GitHub (o con `render.py`)
antes de la entrega: sin ellos el manifiesto referencia iconos que no
existen y la PWA no se puede instalar. El service worker mínimo
(`frontend/public/sw.js`) ya está en su sitio.
