# Branding CommandFlow

Logo: casa con `>_` dentro (casa inteligente con consola), estilo neón futurista.

Colores: `#FF8000` naranja, `#1040F9` azul, `#E6E6E6` gris claro, `#1A1A1A` casi negro.

Modo oscuro: fondo `#1A1A1A`, texto `#E6E6E6`. Modo claro: fondo `#E6E6E6`, texto `#1A1A1A`.

En ambos, naranja como acento principal y azul como secundario, con glow neón.

## Archivos

| Archivo | Uso |
| --- | --- |
| `docs/logo.svg` | Logo maestro, fondo transparente. |
| `favicon.ico` | Favicon multi-tamaño (16/32/48), fondo transparente. |
| `icon-192.png` | Icono PWA 192×192, fondo transparente. |
| `icon-512.png` | Icono PWA 512×512, fondo transparente. |
| `icon-maskable-512.png` | Icono maskable 512×512, fondo sólido `#1A1A1A`, logo al 80%. |
| `apple-touch-icon.png` | Icono iOS 180×180, fondo sólido `#1A1A1A`. |
| `manifest.webmanifest` | Manifiesto PWA. |
| `docs/render.py` | Regenera todos los PNG/ICO desde la geometría de `logo.svg` (escribe en `frontend/public/`). |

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

## Estado (PR #21: PWA completa)

En esta rama `frontend/public/` ya tiene todo lo necesario para la PWA:
`favicon.svg` (el logo original, no la recreación del PR #20),
`favicon.ico`, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`,
`apple-touch-icon.png`, `manifest.webmanifest` y el service worker mínimo
(`sw.js`). El manifiesto referencia los 3 PNG y todos existen, así que la
aplicación se puede instalar como PWA. Si algún icono hay que regenerarlo,
usar `docs/render.py` desde la geometría de `docs/logo.svg` (escribe los
archivos en `frontend/public/`).
