# Industry names — a translation record

The game industry has its own words for the pieces of a game. This file
records what those words actually mean — what the thing *does* — so the
plain names we use instead (see [image-naming.md](image-naming.md)) can
be checked against them. It is a record, not a rule: when an industry
term and a plain name disagree, this file is where the disagreement is
written down.

| Industry name | What it actually is and does | Plain direction |
| --- | --- | --- |
| sprite | A picture that stands for a character or an object and can move around the screen. | Name the thing itself, by what it does. |
| tile | One square piece of the ground. It carries rules: you can walk on it, it blocks you, it slows you down. | A ground piece, named by its job. |
| tileset | A set of ground pieces drawn to belong together, so a whole map can be built from them. | The family the pieces sit in. |
| sprite sheet | Many pictures packed into one image file, cut apart by the program when it runs. | A packing detail; people naming assets never need it. |
| background | The far scenery. It is only looked at; it never interacts with anything. | The `go-by-` names: action first, scenery second. |
| foreground | Near scenery, in front of the play. It can hide things or frame the view. | Also scenery, unless touching it does something. |
| power-up | An object that changes the player for a while when touched: faster, stronger, protected. | Kept out until it stands for something with real-life value. |
| hitbox / collider | The invisible boundary around a thing where "touching" is decided. The picture can be smaller or bigger than its boundary. | The boundary is the thing's real edge; name and picture should not pretend otherwise. |
| spawn point | The place where a character appears at the start, or returns to. | A start place. |
| NPC (non-player character) | A character nobody plays; the program moves it. | A person in the map who is not you. |
| HUD (heads-up display) | The fixed information layer over the game: score, health, time. It does not move with the world. | Information that stays on the screen, not in the map. |
| texture | A surface picture wrapped onto a shape, like paper on a box. | The skin of a thing, not the thing itself. |
| level / map | One whole playable place, with its own start, end and rules. | One place; in our terms, one ritual's ground. |

New industry terms get added here when they are met, with the same three
columns: the term, what it does, and the plain direction it points to.
