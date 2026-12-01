---
name: solidcraft-automation
description: Use when building, changing or delivering a SolidCraft design through its MCP server (tools such as batch, measure, inspect_design) or through solidcraft-cli — a part, enclosure or bracket for 3D printing, sheet metal with a flat pattern, an assembly with joints or URDF, or a drawing sheet — or when a SolidCraft session is using many tool calls or tokens and needs a shorter path from numbers to a verified artifact.
---

# SolidCraft automation

## Overview
SolidCraft ships its own skills: `solidcraft-modeling`, `solidcraft-editing`, `solidcraft-checking`,
`solidcraft-sheetmetal`, `solidcraft-mechanisms`, `solidcraft-reporting`. Read those through
`skill_reference` for command shapes. This skill sits on top of them and adds what a repeatable job needs:

- command scripts that rebuild a design from scratch (`solidcraft-cli run`), for git and CI;
- expected numbers per example, so "it built" is replaced by "it measures what I calculated";
- `run.py` / `verify.py`, which turn sketch dof, feature warnings and volume drift into exit codes;
- a capability list with a verified date and the exact build it was verified on.

Work the numbers out before the first call. Then build in stages and check each stage with `measure`.
A command that succeeds is not a feature that exists: a cut that misses still reports success.

`reference.md` is this skill's index: the headless/bridged tool map, the five invariants and the page
each job reads. Read it once before the first call; then only the topic page you need.

## Before the first call
1. `python3 scripts/preflight.py` — cli version, command registry, a smoke build, and whether the app is installed.
2. In SolidCraft's own chat or any MCP client, call `skill_reference {"skill":"solidcraft-modeling"}`
   (or `solidcraft-sheetmetal` / `solidcraft-mechanisms`). Elsewhere read this repo's `reference.md`,
   then the topic page it points to.
3. `inspect_design {"measure":false,"sketches":false}`. The server's instructions say
   `Backend: connected to the SolidCraft app` when it drives the open app, `Backend: headless` otherwise.
   With timeline features, ask before `new_design` or `open`, which discard unsaved work.
4. Write the plan: parameters with their allowed ranges, placement centred on the origin, every feature,
   the world point of every edge or face pick, and the expected volume and bounding box.
5. Pick the topic page from `reference.md` and read it before building.

## Which reference to read

| Job | Reference | Rebuild it |
|---|---|---|
| plate, bracket, flange, shell | `reference/part-modeling.md` | `examples/01` `02` `03` `04` |
| holes, counterbore, bolt circle, patterns | `reference/holes-fasteners.md` | `examples/01` `02` |
| enclosure for FDM printing (walls, fits, print faces) | `reference/enclosure-fdm.md` | `examples/08` |
| sheet metal, flat pattern, bend table, DXF | `reference/sheet-metal.md` | `examples/05` |
| components, joints, motion, URDF | `reference/mechanisms.md` | `examples/06` |
| drawing sheets, dimensions, PDF/SVG/DXF | `reference/drawings.md` | `examples/07` |
| STEP/STL/3MF export, print orientation | `reference/export-print.md` | `examples/07` |
| how to prove a number | `reference/verification.md` | `scripts/verify.py` |
| MCP tool contracts, batch results, reply cost | `reference/mcp-entry.md` | — |
| error text → fix | `reference/errors.md` | — |
| CLI, version, headless vs bridged | `reference/troubleshooting.md` | — |

## Build
- **Scripts first.** A script is `{"commands":[{command, params}, ...]}`.
  `solidcraft-cli run script.json --save part.sc` rebuilds it from nothing; an MCP `batch` takes the same list.
- **One stage per batch:** (1) parameters, sketch, dimensions, finish, first feature;
  (2) fillets and shell; (3) holes, cuts, patterns. A batch is all-or-nothing on failure.
- **Ids are predictable** inside one script (`l1`, `c1`, `p1`; `sketch.rectangle.center` makes `p1..p5`),
  so later steps in the same batch can use them. Read `created` rather than counting when a constraint
  adds a construction line.
- **Positions that must follow a parameter** come from sketch dimensions to `"origin"` with expressions,
  or expression fields such as `"w/2 - wall - 6"`. A plain number never follows.
- **Picks are world points in plain numbers.** An edge pick snaps to the nearest edge and is refused
  beyond 5% of the body's size; a face is a point on it or its name from `body_topology`.
- **Sketch dof must reach 0.** A sketch with dof left can solve to a different shape after a parameter
  change without an error.

## Verify
- `measure {}` per stage against numbers you computed; tolerance 0.1% on volume (0.1% on long shallow
  arcs), 0.05 mm on the bounding box, logical `faces` for the face count.
- `inspect_design {"measure":false,"sketches":false}` for each feature's `error` and `warning`.
  A `Boolean retry: ...` warning can leave wrong geometry with no error: check that state's volume.
- Change one parameter and measure again: errors empty, centre of mass and box move by the amount you
  computed, every sketch still at dof 0. The tool differs by backend: `set_parameter` when bridged,
  `call_command {"id":"parameters.change", ...}` headless, `run ... --param L=120mm` on a script you do
  not want to keep. `check_parameters` (bridged only) tries values and puts the design back.
- Positions a volume cannot see: `snapshot --view top` against a known size, or
  `body_topology {"faces":"cylinders"}` for each round hole's `radius`, `origin` and `extent`.
- `python3 scripts/run.py build.json --strict` fails on a failed step, a feature warning, or a sketch dof.
- `python3 scripts/verify.py` rebuilds every example in a temp directory and compares it with its expected
  numbers. Run it after a SolidCraft upgrade; `python3 scripts/check_commands.py` catches renamed commands.

## Finish
`file.export {path}` writes `.step` for CAD, `.3mf`/`.stl` for printing, `.urdf` for a robot.
For print output mark each body's print face (`body.print_face`) and export with
`lay_on_print_faces:true` — the MCP `export` **tool** does not pass that option, so send the command
itself (`call_command {"id":"file.export","params":{...}}` headless, `execute` bridged). Check the
export's `print_faces` list. For a drawing, read `drawing.check` before delivery: empty title-block
fields and dimensions off the paper are failures.

## Red flags

| Thought | Do instead |
|---|---|
| "List all commands first" | `find_commands {"query":"hole"}`; the unfiltered catalog is over 100 KB |
| "It reported ok, so it worked" | `measure` against the number you computed |
| "The part is symmetric, the COM check is enough" | take a top view or read the cylinder list |
| "I'll keep the sketch loose, it still builds" | dimension it to dof 0; a parameter change may flip it |
| "The batch failed, resend the whole thing" | fix `failed.index` only; with `failing` and no `failed`, do not resend at all |
| "It fits, the numbers say so" | check the fits against the printer: 0.2–0.4 mm clearance, 2 mm walls (`reference/enclosure-fdm.md`) |

## Capability levels
`capabilities.yaml` is the only source of truth. `verified` means this repo rebuilt it and asserted the
numbers on the recorded SolidCraft build. `pilot` means the commands exist but this repo has not proven the
route: demonstrate it, then have an engineer review it. Never deliver `reference_only` unattended.
