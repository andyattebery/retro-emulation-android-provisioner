# Shader plan S4: a look of several presets

The last plan of the shader piece (`plans/2026-12-24-display-shaders-design.md`, approved 2026-12-24). A working
document: what is built, where, and what each test names. The record is `tasks/2026-12-24-shader-plan-s4.md`.

## What changes

| where | what |
|---|---|
| `reap.appdata.presets` | `chain_problems(facts, presets)`: what RetroArch's Vulkan driver would refuse or drop of the presets loaded as one chain, each a sentence. `loaded_look` and `look_text`: what a look loads and the file reap writes for it, for one preset (S3's `#reference` form) or several (composed) |
| `reap.config.validate` | `_check_shaders` takes a list of presets; `shader_problems` checks a parameter id against every preset's passes and adds the chain's problems, for a look of one too |
| `reap.settings.shaders` | `_preset` hands the whole list on; a chain problem is the app's problem and nothing is written |
| `reap.scan.shaderpack`, `reap.scan.cli` | a `Use` is a look's whole list; Broken says a chain that no longer loads |
| `data/defaults.yaml` | `game-boy-advance`, `game-boy-color`; the two systems' looks once check 60 has shown them |
| `data/profiles.yaml` | the Nova's `mode`, `darken_screen`, `brighten_lcd` (6.0) and `brighten_lcd` (5.0) |
| docs | settings.md, defaults.md, configuration.md, writing.md, scanning.md, devices.md, spec.md |

## The composed file

```
shaders = "<n>"
shader<i> = "<root>/<pass file>"        each preset's passes in order, numbered through
<line><i> = "<as the preset wrote it>"  in PASS_LINES order
textures = "<id>;<id>"                  only with a texture; the first of two with one id
<id> = "<root>/<file>"
<id>_linear, _mipmap, _wrap_mode        as the preset wrote them
<parameter> = "<%f>"                    sorted by id, only where the value isn't the shader's default
```

No `feedback_pass`. A parameter's value: the last preset's that declares the id (its own line, else the shader's
default), then the look's own. A line is written where that isn't the shader's default, and the look is compared at
the value the line gives back (six places).

## The chain's checks, as RetroArch walks it

1. passes: more than 64.
2. textures: two with one id whose file or lines differ; more than 64 after the first of each id is kept.
3. parameters, pass by pass in order: before each declaration, 1,024 ids held already; a second declaration that
   differs in text, default, lowest, highest or step.
4. names, as `init_alias`: each pass with a name puts in `name` and `nameFeedback`; each texture its id. The first
   key there already is the problem, with both owners.

## Tests, each named for its case

- `test_appdata_presets.py`: the composed text for two presets (numbering, lines kept, absolute paths, a texture's
  lines, no `feedback_pass`); a shared id takes the later preset's value, and the shader's default where it sets none;
  the look's own number over both; what reap writes loads as the look; a full preset RetroArch saved over it (relative
  paths, every line spelt out) loads the same, and with one number changed differs by that number; each chain problem;
  the walk's two corners (`XFeedback`, the 1,025th declaration).
- `test_config_shaders.py`: several presets load; a parameter of the second preset is one of the look's; a chain
  problem names the look.
- `test_settings_shaders.py`: a look of several writes the composed file and a second plan lists nothing; RetroArch's
  saved copy with a number changed is left with what differs; reap's own is rewritten when the look's number changes.
- `test_scan_shaderpack.py`: a look whose chain no longer loads is Broken.
- `test_builtin_data.py`: the five names; the two systems; the Nova's numbers; no preset of the shipped pack that is
  usable has a chain problem by itself (the S2 backlog line).

## The device look (check 60 for the two looks)

The RP5 is connected. With the code working: S3's harness (`sf.py`, the settings step kept to RetroArch's shader
lines), a config that gives the GBA and the GBC their looks, a dry run, then the user's "ready", the write, and one
game of each. Then the two defaults.
