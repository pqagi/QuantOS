# url.md — the schema url.html composes to

The URL is the input. Its shape — four segments in a fixed order — is the
typology. The server (qos-adapter) knows nothing else: it converts each
segment to an object, fixes the object's slots, and writes the object's
values into a fixed frame of rows. The composer (url.html) therefore has
one job: build four objects whose values, in order, are exactly what the
page should contain. Nothing is wrapped, escaped, or interpreted on the
server — content carries its own markup.

## 1. The URL

```
https://quantos.one/ht_{base62}/he_{base62}/bo_{base62}/fo_{base62}/base.html
```

- Four segments, always in this order: `ht`, `he`, `bo`, `fo`.
- The separator after each key is `_`. The original separator `+` is
  still accepted, so links published earlier keep working; `_` is
  canonical because some chat and social linkifiers end a link at
  `+`, which truncates a shared URL at its first segment, while `_`
  survives. The base62 alphabet contains neither character, so a
  separator can never be confused with segment content.
- The path must end in `/base.html`.
- Any other path shape is a 404.
- The pipe variant (`pipe_{base62}.html`) is a separate shape and is not
  served by the adapter.

## 2. base62

Each segment is the base62 encoding of one JSON object's text (UTF-8
bytes):

- Alphabet: `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz`
- The bytes are one big number, written in base 62.
- Each leading `0x00` byte becomes one leading `0`.
- The encoding is exactly reversible: encode the object once. Encoding an
  already-encoded or already-stringified value produces a segment whose
  decoded text is a JSON string, not an object — the page then shows the
  object text literally. (This was the old test URL's fault: `{"lang":"en"}`
  appearing inside the `<html>` tag.)

The empty object `{}` encodes as `8Dt` — the canonical empty segment.

## 3. A segment is one JSON object

- Field order is page order: the object's values are written in the order
  the fields appear.
- Field names are index only. They carry no meaning for the server; a name
  exists so a slot (§4) can refer to the field, and so the composer can
  label its editor. There are no special keys — no `attrs`, no `metas`.
  A meta tag is a field whose value is the meta tag text.
- A string value is used as itself. Any other JSON value (number, object,
  array) is used as its compact JSON text.
- **Every field writes.** There are no silent helper fields: if a field
  exists only so a slot can reuse its value, its value still appears in
  the page, in its position. Design objects so each value is wanted where
  it lands.

## 4. Slots: `{{name}}`

Inside a value, `{{name}}` is replaced by the value of the field `name`
in the **same object**, before anything is written:

- Slots resolve after decoding, between the object's own fields only —
  never across segments.
- An unknown name resolves to empty text.
- Double braces are deliberate: single braces are CSS/JS/JSON syntax and
  pass through untouched.

Example — segment `he`:

```json
{"who":"QuantOS","title":"<title>{{who}}</title>"}
```

writes, in order: `QuantOS` then `<title>QuantOS</title>`.

## 5. The frame the values land in

The adapter's rows are fixed data. With `ht…fo` standing for each
segment's fixed values, in order:

```
<!doctype html><html {ht values joined by one space}><head>
[pq.head]
{he values}
</head><body>
[pq.engine]
{bo values}
[pq.footer]
{fo values}
</body></html>
```

Consequences for the composer:

- `ht` values join with a single space into the opening tag — this is
  the `{{attr}}` position of the schema. One field holding the whole
  attribute text (`{"attr":"lang=\"en\""}`) or several fields both work.
- An empty `ht` object still leaves the join space: `<html >`.
- `he` values sit after `[pq.head]`, inside `<head>`. A title is a value
  that is the full `<title>…</title>` text.
- `bo` values sit between `[pq.engine]` and `[pq.footer]`, inside
  `<body>`. A script is a value that includes its own `<script>` tags.
- `fo` values sit after `[pq.footer]`, before `</body>`.
- The anchors `[pq.head]`, `[pq.engine]`, `[pq.footer]` are the server's
  fixed rows. The composer never writes them.

## 6. Worked example (verified live, 2026-12-17)

Segments:

- ht: `{"attr":"lang=\"en\""}` → `4pXJdudELnQRiprVp88qK1wM6zDEL7`
- he: `{"title":"<title>QuantOS</title>"}` → `81oHtOftcq010m0aV6Z8yZzeJWBhVJJZZJzNK7SxymoQYf`
- bo: `{"main":"<p>Hello</p>"}` → `Jwng8PY6TUcNNj8hQvJ6OiD2cY07uEn`
- fo: `{}` → `8Dt`

URL:

```
https://quantos.one/ht_4pXJdudELnQRiprVp88qK1wM6zDEL7/he_81oHtOftcq010m0aV6Z8yZzeJWBhVJJZZJzNK7SxymoQYf/bo_Jwng8PY6TUcNNj8hQvJ6OiD2cY07uEn/fo_8Dt/base.html
```

Page returned:

```html
<!doctype html><html lang="en"><head>[pq.head]<title>QuantOS</title></head><body>[pq.engine]<p>Hello</p>[pq.footer]</body></html>
```

## 7. What this means for url.html

The current url.html is built on the superseded SPEC semantics (special
`attrs` / `metas` keys the old orchestrator interpreted). Under this
schema the composer changes shape:

- Four segment editors, one per segment, each a list of fields
  (name + value), fields editable individually without breaking others.
- The composed object is the fields in editor order; its JSON text is
  encoded once per segment; the URL and the preview frame update from
  the same composed object.
- No field is treated specially by name. If a field's value should not
  appear in the page, it does not belong in the object.

## 8. File type at the ht level

The same URL can return two file types. The adapter decodes the `ht`
segment first and inspects its field values:

- If any `ht` field value contains the attribute text
  `data-qos="blob"`, the request is answered as a **feed**:
  `Content-Type: application/json`, a JSON envelope carrying the four
  segment texts exactly as they arrived in the URL, still
  base62-encoded, with no page assembly. A consumer (for example a
  userscript) decodes the fields itself and streams them where it
  needs them.
- Otherwise the page is assembled as in §6 and returned as
  `Content-Type: text/html`.

The marker is ordinary attribute text inside `ht`; no field name is
special, the check is on the value. The adapter source is in
`adapter/adapter.go` (`blobMode`, `serveFeed`).
