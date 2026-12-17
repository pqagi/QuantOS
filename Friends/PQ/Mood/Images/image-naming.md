# Naming image assets — an experiment

**Status: experiment.** This is a trial convention, not a settled rule.
We do not yet know whether it works in practice, or whether it resonates
with the people who will use it. It stays labelled an experiment until
real use proves it one way or the other.

## Why names need care here

These images are not only for developers. People who have never made a
game will build their own maps from these assets, so a name has to make
sense to someone seeing it for the first time, with no industry
vocabulary behind them. Words like "sprite" or "tile" belong to the game
industry; they say nothing to anyone outside it.

The test we used while drafting this: would a six-year-old understand
the word? A sixteen-year-old understands everything the six-year-old
does, so the younger reading wins. Plain words: home, path, house, tree.

What the industry words actually mean is recorded separately, so the
plain names can be checked against them:
[industry-names.md](industry-names.md).

## A name must carry a function

Naming only what a thing *is* is not enough — a house, on its own, does
nothing. What matters is what happens when a player meets it: can they
go inside it, or do they only pass it on the road? The name has to say
which. The same image can serve both jobs, so the difference cannot
live in the picture; it has to live in the name.

## The leading word is the rule

The first word of the name decides how the whole name is read:

- **Thing first** — `house-in` — the thing is interactive. You can step
  into it; it does something with you.
- **Action first** — `go-by-house` — the action leads, and the thing is
  scenery. You pass it; it does not interact with you.

Words are joined with dashes, then the file extension: `house-in.svg`,
`go-by-house.svg`.

Because a folder listing sorts by the first letters, this also groups
the assets for free: everything you can enter sits under its thing,
everything you pass sits under its action. The name is a small map of
the folder, as well as a label a person can read.

## Assets point at the real world

An asset should stand for something that has value in real life. A tree
in a map can be touched and open a map of real trees nearby; a path can
offer a real route. Purely imaginary objects — a sparkle that exists
only to reward — are kept out until a real use case for them is found.
Names should keep that door open: name the real thing, not the fantasy
version of it.

## Open questions

- A piece of ground carries boundaries and behaviour, and it sits
  somewhere between the beginning and the end of a ritual. Whether a
  name should express that position is undecided.
- The verb set is small on purpose (go-by, in, and a few more at most).
  Whether it stays small enough to learn at a glance is part of the
  experiment.
