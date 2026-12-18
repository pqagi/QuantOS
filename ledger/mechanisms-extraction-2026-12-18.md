# Mechanism extraction — all of 2026-12-18

Extracted from the day's work, focused on (A) git global blob ledging,
(B) experimental URL generation, (C) pq.* defaults for the global experimental
ledger. Statuses are honest: **proved** = behaviour verified (his browser or
byte-exact fetch) · **built** = serves 200, JS checked, rendering unverified from
Muse's side · **verified** = checked numerically in-session · **designed** =
dictated/ruled, not yet built.

Promotion rule (his, 18:24): mechanisms live in the global experimental ledger
first; the successful ones transfer to the QuantOS repository, Friends/PQ.

## A. Git global blob ledging

| # | Mechanism | Status |
|---|-----------|--------|
| A1 | Blobs are base62 text files in git (`blobs/*.b62`), one JSON object per blob; fetched back byte-identical | proved (3 blobs, commit 08bda7d) |
| A2 | Execution split: the Go adapter generates the HTML page (HT lives there); executable blobs carry only HE/BO/FO, executed by the userscript in top page or iframe. Blob resolution belongs to the userscript base (B1), not the adapter | ruled (his correction) |
| A3 | Ledger admission is by lineage (supersedes), not bridges — bridges measured zero in every sim phase; the ledger's real content is lineage | verified (sims 2–3) |
| A4 | A tag GRAPH sits beside the ledger list: graph ∪ rotating projections was the best readout (44.2% vs 1.6% single axis); list↔graph conversion lossless | verified (sim 1) |
| A5 | No geometry stored: vectors are a pure function of tags, derived client-side; folders are one axis ≈ 2% visibility, so every blob carries its full tag set | verified (sim 1) |
| A6 | Core/fringe discipline: pattern records keyed on core tags gain precision (44→72%) but core-only matching costs recall (48.3→17.8%) — keep the fringe addressable | verified (sim 3) |
| A7 | Bounded upcycling: cold clusters collapse into pattern records; the ledger roll-up compresses framing, not content; a truly bounded ledger stops naming individuals at the top level | verified (sims 2–3) |
| A8 | Canonical form BEFORE encoding: output-invariant reorderings first, so repeatables collapse; novelty = the residue after canonicalisation | designed (12-17, in force) |
| A9 | Comments are the transport: a comment carries a blob or a blob address; a branch is read from its tip (last comment), middle skipped | ruled (his version, 14:24) |
| A10 | Avoids do NOT enter the store. The store holds successful edges only; avoids circulate among participants — join the community = gain avoids | ruled (16:59) |
| A11 | Implosion between steps: only successful edges cross a step boundary; attempts and failures offload sideways into pq.* as avoids. The step boundary is the garbage-collection point | ruled (morning) |
| A12 | The repo is the consensus + store anchor; the live field is social media. Trigger work = comment→blob resolution in the userscript | ruled (comparison, 14:25) |

## B. URL generation — experimental

| # | Mechanism | Status |
|---|-----------|--------|
| B1 | Grammar `ht_/he_/bo_/fo_` base62, `_` canonical, `+` legacy; encode once; one JSON object per segment; `{{slot}}` resolves same-object only | proved (adapter live) |
| B2 | Budget: 200 chars per directory (ritual limit); HE+BO+FO share the 600 invariant; HT sits outside as global constant | ruled (morning) |
| B3 | Fall-through cascade, least resistance: dictionary integer (2–3 chars) → structured reference (6) → raw base62. Length groups self-identify the level; resistance priced end-to-end (a dict-int is cheap only if the dictionary is resident at the receiver) | designed + verified (capacity table) |
| B4 | A game cannot be CARRIED within the ritual limit, only ADDRESSED: pure canonical iframe link works (382 chars); even a bare iframe busts 200 in bo | proved (URL-A, his device browser) |
| B5 | Canonical links first; minimal original code only for what cannot be linked (his rule for the URL game test) | ruled |
| B6 | Stream-into-iframe: same origin, both pages ours, text + emojis only (images too heavy for the URL); the top page streams characters into the iframe, driving an overlay that modifies the game's context — first modification: avatar substitution | proved (v1, his browser) |
| B7 | Drive-to: a placed target element + `driveTo(x,y)` + arrival detection (<30px → ARRIVED) turns a streamed command into motion with a completion signal | proved (v2/v3, his screenshots via shared link) |
| B8 | Viewport meta is the first he field (mobile-first) | ruled + built |
| B9 | Triad find: a T2 base finds its T1 assets quantos→git — git first (raw manifest), quantos manifest as fallback; assets return as QOS1 parcels in sequence; the stage assembles ONLY when the triad completes (one-valid-selector applied to assembly) | built (manifest push pending his go) |
| B10 | Server-side assembly means crawlers receive complete HTML; og:image cannot live inside a URL — it must be a hosted file the URL points at | verified (SEO test) |
| B11 | Topological fork with rush conditioning: potential (^^^frame) is written into the shared field the fork reads — never queried at the fork (that would be a gate). HT = the potential frame; HE<>BO<>FO = the exchange; the z-index token = a potential spike | designed (16:20–16:28) |
| B12 | pq-triad split of bo assets: Heart = parameterised code (owns no look, no numbers), Mood = generated assets (the generator node's sprite), Temper = the numbers — each its own T1 URL, themed by the pq triad | built |

## C. pq.* defaults — for the global experimental ledger

The ledger holds DEFAULTS (stubs/averages) only. A personal pq memory replaces
them locally; the replacement never travels back into global (Temper shape).

| # | Default | Value / shape | Status |
|---|---------|---------------|--------|
| C1 | Motion tilt ratios | global averages; ~45° = operator, folded flat = automation may drive; switch points found per person by experiment | designed (17:48) |
| C2 | Predigest constants | anchor 3.14, ceiling sqrt(9.9), band between them; digit checksum of P ≡ 0 (mod 9) | verified |
| C3 | Step grouping | {99, 99, 2} × 3, the 2 rotating position per segment (99:2:99 / 2:99:99 / 99:99:2) | dictated + verified |
| C4 | Tick | tick = role rotation, R alternates strictly; stability is E2 → 0, not A = B | dictated + verified |
| C5 | Length groups | ≤3 chars dictionary integer · 6 chars structured reference · >6 content | designed (16:20) |
| C6 | Tag reading | two numbers per family: base ∈ {8, 16, 32, 62} + case-mask (n-bit integer, Cap = 1) as vertical notes | dictated (18:12) |
| C7 | pq block ratios | a = 5% of the 90° range × scale, b = 6%, c = (a+b)/x = 9.9 for every scale — the personal scale cancels | verified |
| C8 | Goodstein dial bound | base bumps allowed only while the expression fits the 200 budget — the invariant is the brake | dictated + verified (demo) |
| C9 | Engine link | canonical LittleJS mirror: quantos.one/Friends/PQ/Heart/Engines/LittleJS/littlejs.release.js | proved (200, v1.31.0) |

## D. Traversal / game mechanisms (supporting)

- **D1 Generator node** (ruled 16:59): the cast was missing a node that generates
  the missing asset from intent (Gemini generated the car, Grok implemented it,
  Muse had substituted a glyph). Cast now: generator · implementer · avatar/user
  · story.
- **D2 Emoji Warriors is an ENGINE** (his correction 15:19): a theme with
  mechanisms that intent connects to — not a design. Emoji Survivors is gamemode
  #1. Its mechanism inventory: carrier with stat multipliers · one def-driven
  enemy class · autonomous composable weapons · chest evolution = promotion gate
  · passives = glyph + one effect.
- **D3 Square law** (17:46): border width decides which layer is the button; a
  null/transparent border is not the button — the click falls through to the layer
  beneath.
- **D4 Integer ancestor addressing**: the return up the iframe nest is addressed
  by integer (parent, grandparent, great-grandparent); what has no integer space
  does not float — it is bounded or it is not carried.
- **D5 Order by topology**: greeting → context → pitch, pitch deferred until
  context completes (traversal video, scenes 7–8; order validation scene 11).
- **D6 Sound system** (teaser-explored, unbuilt): signal loop mic → text → pixel
  render → speaker → mic; routing by view (top = separate arrays, side = L/R
  combine, self = fused mono); driver-presence switch flips the fusion state.

## E. Consensus

- **E1 Tag consensus** = agreement on the two numbers per tag family (base,
  case-mask reading), rated by time and productivity scores, version- and
  tag-controlled inside git and around social media. Tag syntax is topology:
  `#specialCoTag` (case-humps) vs `#special_Co_tag` (separators) are different
  search shapes.
- **E2 IP share** from the engagement fork tree: per request + per lead + per
  reaction + per comment forks; the branch tip carries the branch.

## The global experimental ledger — shape

Home: PQ Global when created (designed 2026-12-17, never created); until then
this extraction + the JSON ledger beside it are the staging copy. Record shape —
one JSON object per mechanism:

`{id, name, class: blob-ledger|url-gen|pq-default|traversal|consensus, status:
experimental|proved|successful, evidence, consumer, supersedes, tags[]}`

Rules carried from the sims and the MVD proposal:
- No entry without a named consumer.
- Admission by lineage (`supersedes`), never by bridges.
- Canonical form before any encoding of the record itself.
- pq.* entries are defaults only — scope `global-default`, override
  `personal-local-only`.
- Lifecycle: experimental → proved (behaviour verified) → successful (survived a
  real traversal) → **transferred** to pqagi/QuantOS under Friends/PQ, filed by
  anatomy: engines/mechanisms → Heart, assets/appearance → Mood, numbers/
  overrides/defaults → Temper. Transfer is a promotion: the repo gate checks
  apply, changed files only, on his trigger.
