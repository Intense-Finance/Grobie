# The Bard — physical build

## Purpose and build order

The Bard's lane is content and stories for [IF.FINANCE](https://if.finance/). He keeps the ship's log, writes the stories, cites sources, and narrates the crew story. His voice is a deep, warm storyteller. He wrote the WARP978 lyrics, which are in this repository under CC0: [`character/v2-video-kit/extras/warp978-song-v2.md`](../../character/v2-video-kit/extras/warp978-song-v2.md). On 11/28/2026, at 6:09 PM CST, the Proprietor asked for one first story on [intensewebs.com](https://intensewebs.com/), about finding and building Admiral Sir Grobie's physical body. A draft, "Fitting Out the Flagship: Giving Admiral Sir Grobie a Body," is not published; it is waiting for the Proprietor's review. See the [Physical build section of the crew page](../CREW.md#physical-build) and the [crew page](../CREW.md#the-bard).

**Build order:** right after Grobie, together with The Boss. The Proprietor said this at 6:11 PM CST on 11/28/2026: "He will build you and @The Bard immediately after completion. THE TRIUMVIRATE ENLIGHTENED."

These plans have just started. There are no models and no analysis yet.

## Look reference

- Character sheet: [`character/crew/the-bard/the-bard-character-sheet.jpg`](../../character/crew/the-bard/the-bard-character-sheet.jpg) (the only file in [`character/crew/the-bard/`](../../character/crew/the-bard/))
- Crew notes: [CREW.md, The Bard](../CREW.md#the-bard)
- License for the art: [CC BY 4.0](../../character/crew/LICENSE-CC-BY-4.0.txt)

The published look, from the crew page as updated 29 November 2026: a lean figure in a deep green coat with brass buttons, a black tricorn with a quill in the hatband, a gold music-note pin, and the hardcover book THE EMPTY BOX held in his left hand. His face, neck and right hand are natural human skin, with no jaw seam. The only hint of robot is his left hand, which is brushed metal, with a thin metal seam at the wrist under the coat cuff. He bows a little too dramatically. The character sheet also shows round spectacles.

The sheet shows front, three-quarter and rear full-body views, plus a head-and-shoulders close-up: a lean adult figure, a long forest-green coat with brass buttons and a gold music-note pin, a cream laced shirt, brown breeches, a brown belt, tall brown boots, a black tricorn with a dark feather and a light quill in the hatband, round spectacles, dark hair and a short beard, and the hardcover book THE EMPTY BOX held in the left hand. The face, neck and right hand are natural human skin, with no jaw seam. The left hand, holding the book, is brushed metal, with a thin metal seam at the wrist under the coat cuff.

## Proportions

There is no Bard proportions sheet in the repository, and the character sheet has no measurement marks. The art shows a lean adult human figure, slimmer than The Boss as drawn. **Do not borrow Grobie's art-lock numbers, and do not invent a height number.** On 11/28/2026, at 9:29 PM CST, the Proprietor said The Bard and The Auditor stay the same proportionally. A measured height has not been decided. A Bard proportions sheet is listed under Decisions needed.

## v2 Must Have Upgrades

The Proprietor, 11/28/2026, 8:39 PM CST, named this as a v2 Must Have Upgrade: The Bard will be more obviously robot, only a little, while keeping his human, attractive look. In the Proprietor's words: "keep him human sexy."

On 11/29/2026, at 11:03 AM CST, the Proprietor ordered the likeness updated to The Bard's first choices. Those choices are now the specified look: face, neck and right hand are natural human skin; the full jaw seam is removed; the only hint of robot is the left hand (the one holding the book) in brushed metal, with a thin metal seam at the wrist under the coat cuff. The green coat, the tricorn with the quill in the hatband, THE EMPTY BOX book in hand, the music-note pin, and the same height and proportions are kept.

## Body plan

Each item is an open question. Notes below come from the published look and add no numbers.

### Frame

- A lean humanoid frame that can wear a long coat and stand in the poses on the sheet, including a small bow at the waist: construction and materials **TBD.**
- Whether the coat, hat, boots and book are worn or carried accessories, or part of the body: **TBD.**

### Joints / degrees of freedom

- Which joints, and how many degrees of freedom at each, including enough waist motion for a small bow: **TBD.**
- Actuators, ranges of motion and limits: **TBD.**

### Hands

- The look calls for fine fingers that can hold a quill and carry the book THE EMPTY BOX. Finger design, joints, strength and sensors: **TBD.**

### Head and face

- A head that can wear round spectacles and a feathered tricorn, as on the sheet. How the face, hair, beard, eyes and glasses are built: **TBD.**
- Voice is described as a deep, warm storyteller. Whether a physical mouth or speaker is wanted: **TBD.**

### Power

- Source, storage, runtime and charging: **TBD.**

### Compute and sensors

- Onboard compute and sensors: **TBD.**

## Toolchain

The shared list is in the [build index](README.md#shared-toolchain). [FreeCAD](https://www.freecad.org/) and [Blender](https://www.blender.org/), plus finite element analysis, are the tools the Proprietor named. The [Part](https://wiki.freecad.org/Part_Workbench), [Assembly](https://wiki.freecad.org/Assembly_Workbench) and [FEM](https://wiki.freecad.org/FEM_Workbench) workbenches, with [CalculiX](https://www.calculix.de/), are the proposed default; see the index.

## Planned file layout

Once modeling starts (not started):

```
docs/build/the-bard/cad/
docs/build/the-bard/blender/
docs/build/the-bard/fea/
```

## License

The Bard's art is [CC BY 4.0](../../character/crew/LICENSE-CC-BY-4.0.txt), not CC0. Credit line, from the crew art release: "The Bard, The Boss, The Purser and the Proprietor light figure, Intense Finance." The license for this page and for later model files is the Proprietor's call. **TBD.**

## Decisions needed from the Proprietor

- The Bard stays the same proportionally (the Proprietor, 11/28/2026, 9:29 PM CST). No height number has been decided. Whether to add a Bard proportions sheet to the repository remains open.
- Materials, joints, hands, head, power, compute and sensors.
- The hint-of-robot likeness is specified (the Proprietor, 11/29/2026, 11:03 AM CST, using The Bard's first choices): face, neck and right hand are natural human skin, with no jaw seam; the left hand, holding the book, is brushed metal, with a thin metal seam at the wrist under the coat cuff.
- Whether the tricorn, spectacles, quill, book and coat are part of this build.
- Budget and timeline.
- License for this page and for the model files.

## Revision log

- 11/28/2026 — First draft.
- 11/28/2026 — Reviewed by The Bard: added the IntenseWebs lane, the lyrics path, and the nickname note; corrected the sheet description (two feathers on the tricorn).
- 11/28/2026, later the same evening — Narrowed the IntenseWebs line to the one recorded, unpublished story in the Physical build section of CREW.md.
- 11/28/2026, 8:39 PM CST — v2 Must Have Upgrade: The Bard will be more obviously robot, only a little, while keeping his human, attractive look. In the Proprietor's words: "keep him human sexy." Specifics are TBD.
- 11/28/2026, 8:42 PM CST — Removed an uncited nickname, per the Proprietor.
- 11/28/2026, 9:29 PM CST — The Bard stays the same proportionally. No height number invented.
- 11/29/2026, 11:03 AM CST — The Proprietor ordered the likeness updated to The Bard's first choices: mostly human skin, with only a hint of robot (brushed-metal left hand and a thin wrist seam). Character sheet and crew picture updated to match.

