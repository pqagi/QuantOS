# TV objects — the three-URL clause

Every object offered to the TV (splats/tv-parent.html) is one JSON
file. Whoever generates an object generates its long URLs inside
that JSON file. Long URLs live in files, never in chat messages:
chat truncates them, files carry them whole.

## The clause

Each object carries exactly three QuantOS long URLs. A long URL is
the full four-segment form, on quantos.one, ending in /base.html:

    https://quantos.one/ht_{base62}/he_{base62}/bo_{base62}/fo_{base62}/base.html

The three URLs, in this order:

1. `shot_portrait` — the object's screenshot render at 8:16
   (portrait). A picture of the object, generated from its logic.
2. `software` — the object itself, runnable: the page or game the
   URL assembles.
3. `shot_landscape` — the object's screenshot render at 16:8
   (landscape). The same object, the wide frame.

## Shape

    {
      "name": "Bridge Run",
      "urls": {
        "shot_portrait": "",
        "software": "https://quantos.one/ht_.../he_.../bo_.../fo_.../base.html",
        "shot_landscape": ""
      }
    }

Field rules:

- `name` is required; it is the label the TV shows.
- Each URL is either a full long URL or an empty string. An empty
  string means that face has not been generated yet.
- No other URL form is an object face: no short links, no bare
  file paths, no foreign hosts.

## How the TV consumes it

The TV overlay offers a multi-file JSON upload. Each uploaded
object appears in the overlay with one button per face that
exists; picking a face loads that URL into the stage iframe. The
main address never changes and never grows: objects arrive as
files, selection only overrides the stage source.

An example object lives at tv-objects/bridge-run.json.
