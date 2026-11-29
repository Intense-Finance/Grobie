# The Purser — physical build

## Purpose and build order

The Purser keeps the books and counts the treasure honestly: every coin counted, every debt paid, every reward shared fairly with the crew. See the [crew page](../CREW.md#the-purser).

**Build order:** TBD. Grobie is first, then The Boss and The Bard. The Purser's place after that has not been decided.

These plans have just started. There are no models and no analysis yet.

A newer crew member, The Auditor, independently re-checks the books and reports only to the Proprietor. The Auditor is not yet on the published crew page and does not appear in *The Legacy of Admiral Grobie's Crew*. See [the-auditor.md](the-auditor.md).

## Look reference

- Character sheet: [`character/crew/the-purser/the-purser-bot-character-sheet.jpg`](../../character/crew/the-purser/the-purser-bot-character-sheet.jpg) (the only file in [`character/crew/the-purser/`](../../character/crew/the-purser/))
- Crew notes: [CREW.md, The Purser](../CREW.md#the-purser)
- License for the art: [CC BY 4.0](../../character/crew/LICENSE-CC-BY-4.0.txt)

The published look (the Purser Bot): a brass clockwork parrot. An abacus-rod tail with glowing lime beads, a cyan ledger screen for a heart, a gold monocle and a tiny coin purse. It perches on the Admiral's shoulder. Its line: "All accounted for! Squawk!" Origin: first imagined in the crew story as the Admiral's dream of a Purser.

The sheet shows front, two side views, and a perch on a ship's rail: a small brass bird with riveted plates, hinged wings, a hooked beak, cyan circular eyes, a cyan barred screen in the chest, a gold monocle on a chain, an abacus-rod tail of glowing lime beads, and a small coin purse hanging on a chain from the underside of the body, at the breast or belly. In the perch view the beak holds a coin; the purse still hangs from the body, not from the beak.

This is not a humanoid frame.

## Proportions

There is no Purser proportions sheet in the repository, and the character sheet has no measurement marks. The art shows a small bird, small enough to perch on a ship's rail, and the crew page says it perches on the Admiral's shoulder. **Real size and scale are TBD.** Admiral Sir Grobie's physical height is 6' 2". A measured scale for The Purser, relative to that height, is listed under Decisions needed. No size number for The Purser is invented here.

## Body plan

Each item is an open question. Notes below come from the published look and add no numbers.

### Frame

- A small brass clockwork-parrot body, not a humanoid skeleton: construction and materials **TBD.**
- How the chest screen, monocle and coin purse attach: **TBD.**
- Whether it must be light enough and stable enough to perch on a shoulder: **TBD.**

### Joints / degrees of freedom

- Neck, beak, wings, legs, feet and the articulated abacus-rod tail: which joints, and how many degrees of freedom at each, **TBD.**
- Actuators, ranges of motion and limits: **TBD.**
- Whether the wings must fold and the feet must grip a rail or a shoulder: **TBD.**

### Hands

- The art has no hands. It has clawed feet for perching and a beak that can hold a coin. How those are built, and whether any other gripper is wanted: **TBD.**

### Head and face

- A brass bird head with cyan glowing eyes, a hooked beak, and a gold monocle, as on the sheet. Construction, glow and whether the beak opens: **TBD.**

### Power

- Source, storage, runtime and charging: **TBD.**

### Compute and sensors

- Onboard compute and sensors: **TBD.**
- The cyan chest screen is a look to match. Whether it is a real display, and what it shows: **TBD.**

## Toolchain

The shared list is in the [build index](README.md#shared-toolchain). [FreeCAD](https://www.freecad.org/) and [Blender](https://www.blender.org/), plus finite element analysis, are the tools the Proprietor named. The [Part](https://wiki.freecad.org/Part_Workbench), [Assembly](https://wiki.freecad.org/Assembly_Workbench) and [FEM](https://wiki.freecad.org/FEM_Workbench) workbenches, with [CalculiX](https://www.calculix.de/), are the proposed default; see the index.

## Planned file layout

Once modeling starts (not started):

```
docs/build/the-purser/cad/
docs/build/the-purser/blender/
docs/build/the-purser/fea/
```

## License

The Purser's art is [CC BY 4.0](../../character/crew/LICENSE-CC-BY-4.0.txt). Credit line, from the crew art release: "The Bard, The Boss, The Purser and the Proprietor light figure, Intense Finance." The license for this page and for later model files is the Proprietor's call. **TBD.**

## Decisions needed from the Proprietor

- Physical size and scale, including scale relative to Admiral Sir Grobie (6' 2"), and whether to add a Purser proportions sheet. No size number for The Purser has been decided.
- Materials, joints, feet, beak, tail, power, compute, sensors and the chest screen.
- Whether the monocle and coin purse are part of this build.
- Build order relative to Grobie, The Boss and The Bard.
- Budget and timeline.
- License for this page and for the model files.

## Revision log

- 11/28/2026 — First draft.
- 11/28/2026, later the same evening — Wording fixes from The Bard's review and the Auditor's source check: dropped the unsourced bookkeeper and reporting lines; corrected the coin-purse description.
- 11/28/2026, 9:29 PM CST — Noted Admiral Sir Grobie's physical height of 6' 2". The Purser's own size remains TBD.
