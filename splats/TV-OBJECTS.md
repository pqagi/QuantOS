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

## Sketch first

The order of the three URLs is a rule, not a preference:

1. The object's plan is written first (elements, positions, frame).
2. URLs 1 and 3 - the sketches - are generated from the plan.
   A sketch is hand-drawn in form: rough strokes on paper, drawn by
   the shared generator (tv-objects/sketchgen.py) from the plan's
   elements, at 8:16 and at 16:8. It is never a capture of the
   finished software; it is the drawing the software is built from.
3. Only then is URL 2 - the software - generated, implementing the
   same plan.

All three faces carry the same object id: a `qos-object` meta in
the head segment (the sketches also carry it inside the drawing).
The id is the coherence thread between plan, sketches and
software.

Enforcement is mechanical, at both ends:

- The TV withholds the software face until both sketch faces are
  present in the object: an object with software but no sketches
  shows "sketches first - software locked" and cannot be played.
- tv-objects/validate_tv_object.py checks a finished object:
  sketches present, sketches drawn from a plan, one id across all
  three faces. An object that fails is not an object.

Any AI generating objects for the TV follows the same order:
plan, sketches, software, validation, then the JSON file.
