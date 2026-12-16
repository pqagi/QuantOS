# Base — html templates

The four hardcoded template parts every QuantOS page is composed from.
Each part is selected by a base62 key in the page's URL:

    /ht+{key}   html element and its attributes
    /he+{key}   head: title, metas, font, css, js
    /bo+{key}   body: html, css, js, engine_html
    /fo+{key}   footer: js, html, closing structure

## Permanent anchors

Three shortcode anchors are permanent in every composition and are
never keyed:

- `[pq.head]` — permanent head content, ending with `</head>`
- `[pq.engine]` — permanent content immediately after the engine
- `[pq.footer]` — permanent content before the body ends, closing
  `</div></body></html>`

Everything keyed varies. The anchors never do.

## Files

- `ht.html`, `he.html`, `bo.html`, `fo.html` — the default part for
  each slot. Keyed variants are produced by the structurer page and
  held in cache in this same shape.
