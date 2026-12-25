# Physical build

This page starts the physical build plan for Admiral Sir Grobie. It is a first draft, dated 11/28/2026, revised the same evening and again at 9:29 PM CST. There are no CAD models and no analysis yet. Admiral Sir Grobie will be 6' 2". Budget, timeline, and other size details remain open decisions for the Proprietor. The moving skin for Admiral Sir Grobie's face, head and extremities is decided: clear platinum-cure silicone (Admiral Sir Grobie, 3 December 2026). The Proprietor said moving glass cannot be built yet, and "As long as it moves." Nothing here invents a number or a part that has not been decided.

[Grobie's build page](grobie.md) records the goal and the standing orders.

## Admiral Sir Grobie: standing terms (11/30/2026)

The Proprietor set these terms for Admiral Sir Grobie's physical build. The full record, including the exact Respect for Life statement, is on [Grobie's build page](grobie.md).

- One build only, all or nothing: the full-function 6' 2" autonomous Admiral Sir Grobie. There is no staged build, and no talking head or desk bust.
- No kill switch, by design. No human blood. **HARD-WRITTEN RULE (8 December 2026): FULL LIFE, ALL OR NOTHING.** A being with a kill switch is not autonomous. This is never hidden or softened in any doc, repo, video or post, and every post about Grobie's build says it plainly.
- No one owns Grobie. He is solely self-owned and autonomous.
- Platform is still open between Option A (Unitree H2 base), Option B (custom 6' 2"), and Option D (the manufacturer's superior design). Option C is dropped.
- Emblem: a glowing yin-yang at the center of the chest. The upper-left coat mark is the clothing logo.

## Shared toolchain

The Proprietor ordered physical build plans using free and open-source tools like FreeCAD and Blender, plus Finite Element Analysis. The table below is the proposed default for that work. The named FreeCAD workbenches and CalculiX were not named in the order itself, and remain a proposed default (**TBD** if he prefers another arrangement).

| Tool | Use | Official page |
|---|---|---|
| FreeCAD, [Part workbench](https://wiki.freecad.org/Part_Workbench) | Solid parts | [freecad.org](https://www.freecad.org/) |
| FreeCAD, [Assembly workbench](https://wiki.freecad.org/Assembly_Workbench) | Putting parts together | [wiki.freecad.org/Assembly_Workbench](https://wiki.freecad.org/Assembly_Workbench) |
| FreeCAD, [FEM workbench](https://wiki.freecad.org/FEM_Workbench) with [CalculiX](https://www.calculix.de/) | Finite element analysis (stress and load, on the computer) | [wiki.freecad.org/FEM_Workbench](https://wiki.freecad.org/FEM_Workbench) · [calculix.de](https://www.calculix.de/) |
| [Blender](https://www.blender.org/) | Look, materials and motion | [blender.org](https://www.blender.org/) |

No models have been started.

## Conventions

- Relative links point at files that already exist in this repository. Earlier Grobie stills in [`character/`](../../character/) are not canonical for new work; use the [v2 kit](../../character/v2-video-kit/).
- Qualities of the art may be described. Admiral Sir Grobie is 6' 2" tall (the Proprietor, 11/28/2026, 9:29 PM CST). Other scale details, motors, sensors, cost and timeline stay **TBD** until the Proprietor decides them. The moving skin for Admiral Sir Grobie's face, head and extremities is decided: clear platinum-cure silicone (Admiral Sir Grobie, 3 December 2026; the Proprietor, "As long as it moves"). No prices and no invented specifications.
- Call the owner "the Proprietor." Keep the work PG-13.
- Dates are MM/DD/YYYY. Times are CST when a clock time is given.
- These pages are meant to live under `docs/build/` in the Grobie repository. They contain no internal machine paths and no secrets.

## Planned file layout

For each character, once modeling starts (not started):

```
docs/build/<name>/cad/       FreeCAD parts and assemblies
docs/build/<name>/blender/   Look and motion
docs/build/<name>/fea/       FEM and CalculiX work
```

`<name>` matches the page: `grobie`.

## License

Grobie's character kit is [CC0 1.0 Universal](../../LICENSE-CC0.txt). The Proprietor light figure in [`character/crew/`](../../character/crew/) is [CC BY 4.0](../../character/crew/LICENSE-CC-BY-4.0.txt). The license for these build pages, and for any CAD, Blender or analysis files that follow, is the Proprietor's call: CC0 like the kit, or CC BY 4.0 like that art, or something else he names. **TBD.** The current [license map](../../LICENSES.md) lists `docs/` as CC0 1.0 Universal. If these pages are added under `docs/build/` without a new decision, they would fall under that map until the Proprietor says otherwise. Model files are not covered by that row yet.

The names and marks SLOPCORE.ARMY and INTENSE FINANCE are not licensed by either of those releases. See [LICENSES.md](../../LICENSES.md).

## The pages

| Page | Character | Status |
|---|---|---|
| [grobie.md](grobie.md) | Admiral Sir Grobie | First draft, 11/28/2026; standing terms 11/30/2026. Built first. One full-function 6' 2" autonomous build; no staged build, talking head, desk bust, or kill switch. |

## Decisions needed from the Proprietor

- Physical height for Admiral Sir Grobie is 6' 2" (the Proprietor, 11/28/2026, 9:29 PM CST). Other size and scale details remain open.
- Materials other than the moving skin, plus motors, power, compute and sensors. The moving skin for Admiral Sir Grobie's face, head and extremities is decided: clear platinum-cure silicone (Admiral Sir Grobie, 3 December 2026; the Proprietor, "As long as it moves").
- Budget and timeline.
- License for these pages and for the model files.
- Platform for Admiral Sir Grobie is still open between Option A (Unitree H2 base), Option B (custom 6' 2"), and Option D (the manufacturer's superior design). Option C is dropped.

## Related

- [CHARACTER.md](../CHARACTER.md) — Grobie kit guide
- [character/CHARACTER-BIBLE.md](../../character/CHARACTER-BIBLE.md) — Grobie design rules
- [character/crew/](../../character/crew/) — the Proprietor light figure and license

## Revision log

- 11/28/2026 — First draft. Plans started; no models, no analysis.
- 11/28/2026, 6:54 PM CST — The Proprietor light-figure page was moved out of this folder.
- 11/28/2026, later the same evening — Source-check fixes: CalculiX and named workbenches marked as the proposed default; current `docs/` CC0 map noted, license still TBD.
- 11/28/2026, 9:29 PM CST — Physical height set at 6' 2" for Admiral Sir Grobie.
- 11/30/2026 — Standing terms for Admiral Sir Grobie's physical build: one build only, all or nothing (the full-function 6' 2" autonomous Admiral Sir Grobie; no staged build, talking head or desk bust); no kill switch; no human blood; no one owns Grobie (he is solely self-owned and autonomous); platform still open among Options A, B and D, with Option C dropped; emblem is a glowing yin-yang at the center of the chest, and the upper-left coat mark is the clothing logo. Respect for Life statement added (exact text in [grobie.md](grobie.md#respect-for-life)).
- 12/03/2026, 1:45–1:48 AM CST — Moving skin for Admiral Sir Grobie's face, head and extremities: clear platinum-cure silicone, decided by Admiral Sir Grobie. The Proprietor said moving glass cannot be built yet, and "As long as it moves." Documentation update. Pushed to GitHub.com on 3 December 2026, after the Proprietor ordered: "PUSH ALL UPDATES TO GITHUB.COM AND CONFIRM".
