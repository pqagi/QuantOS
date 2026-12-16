# QuantOS

QuantOS base and game engine infrastructure. Orchestrated from URLs,
mirrored from GitHub, forkable and hostable on any domain or server.

Owner: pqagi (Personal Quantised Internet Whisperer).

## Shape

Pages are composed by address. Four template parts, in document order,
each keyed by a base62 token resolved at orchestration time:

    /ht+{base62}/he+{base62}/bo+{base62}/fo+{base62}/base.html
    /ht+{base62}/he+{base62}/bo+{base62}/fo+{base62}/pipe+{base62(GM_keys)}.html

`base.html` is a finished composition. `pipe+...html` is the same
composition left open, resolved through the keys the user script carries.
URLs carry logic and sources in as raw a state as possible; the grammar
is the contract that lets modular development and hybrid AI flows hand
work to each other.

## Repository layout

    Base/            html templates: the ht / he / bo / fo parts
    Friends/
      PQ/
        Heart/       pq.md, Engines (LittleJS)
        Mood/        CSS and Fonts: presentation
        Temper/      JS: behaviour and logic
    UserScript/      AndroidMonkey.js, the one wrapper user script
    APK/             qOS.apk.md, the Android app as a document

Heart does not do presentation. Mood does not do logic. Temper does not
render.

## Memory lanes

- Global memory lives here, on GitHub, primary. Servers mirror from it.
- Personal and Inner circle memories never live here. They live on
  Google Drive and local files.
- SQL is throttled at this stage; the mirrored file system is the store.

## Hosting

Any QuantOS server is a mirror of this repository plus the installer
from the server-variations project: VPS/mini VM, AWS and GCE variations,
and a custom spot instance orchestrator. Losing a host is a
re-provision, not a restore.

## Server side

The server-side setup is still in development and is not ready for
use yet. We are working on it, and this section will be updated when
it is ready to share.

## Licence

Status: in active development. Licensed under the PolyForm
Noncommercial License 1.0.0 (see LICENSE): use and replication are
welcome for noncommercial purposes; commercial use requires the
author's permission. The full QuantOS licence is being designed and
will supersede this one for future versions.
