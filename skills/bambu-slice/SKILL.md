---
name: bambu-slice
description: Slice STL or 3MF models for a Bambu Lab printer with the Bambu Studio command line, and read print time and filament use from the result. Use when the user asks to slice a model, check that a part slices, estimate print time or filament, or make a .gcode.3mf file. This skill does not send jobs to a printer.
---

# Slice with Bambu Studio

Bambu Studio slices headless from its command line. A small part slices in a
few seconds.

## Executable

| OS | Path |
| --- | --- |
| Windows | `C:\Program Files\Bambu Studio\bambu-studio.exe` |
| macOS | `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio` |

On Windows the executable is a GUI program: it writes nothing to stdout or
stderr, and `--help` shows nothing. Read `result.json` for the result.
PowerShell does not wait for a GUI program: use
`Start-Process -Wait -PassThru`, or the command returns before the slice ends.
Bash and nushell wait.

## Profiles

A slice needs three profiles that agree: machine, process, and filament.

- System profiles: `resources/profiles/BBL/{machine,process,filament}/*.json`
  in the install directory (on macOS, `Contents/Resources/profiles/BBL`).
- User presets: `BambuStudio/user/<account id>/{machine,process,filament}/` in
  the config directory (`%APPDATA%` on Windows,
  `~/Library/Application Support` on macOS).
- The names of the presets that the user last selected in the GUI are in the
  `presets` object of `BambuStudio.conf` in the config directory. Use them
  unless the user asks for other presets. `profiles/BBL.json` maps the name of
  each system preset to its file.

Each process and filament name ends with a printer code, such as
`@BBL A1M` for the A1 mini 0.4 nozzle. Use a process and a filament with the
code of the machine. A mismatch fails with return code -17.

## Resolve the presets

Do not give the preset files to the command line directly. It ignores their
`inherits` and `include` keys and does not report an error. The result has
default settings, such as a wrong layer height, and start and end G-code that is
not for the printer and can move the axes past their limits.

`resolve-presets.py` in this skill's folder writes complete presets:

```sh
python3 <skill folder>/resolve-presets.py --out presets --bed "Textured PEI Plate" \
  "Bambu Lab A1 mini 0.4 nozzle" "0.20mm Standard @BBL A1M" "Bambu PLA Basic @BBL A1M"
```

It writes `machine.json`, `process.json`, and `filament.json` into the `--out`
folder. `--bed` sets the build plate, which sets the bed temperature. The
command line assumes a Cool Plate if no plate is set. Ask the user which plate
they use if you do not know. A smooth PEI plate is `High Temp Plate`. To change
a setting, edit the written file.

## PLA temperatures

The nozzle temperature for Bambu PLA depends on the printer:

- A1 mini: 220 °C for the first layer and 200 °C for the other layers. In
  `filament.json`, set `nozzle_temperature_initial_layer` to `["220"]` and
  `nozzle_temperature` to `["200"]`.
- P2S: use the temperatures of the preset.

## Command

The command line reads STL and 3MF. It does not read STEP (return code -6),
so export STL from the CAD tool. Make the `--outputdir` folder before you
slice: without it, `result.json` goes to the working directory. Use an absolute
path for `--outputdir`: with a relative path, `--export-3mf` fails on macOS. Use
forward slashes in paths. Separate the machine and process files with `;`.

```sh
"C:/Program Files/Bambu Studio/bambu-studio.exe" \
  --slice 0 --arrange 1 --orient 0 \
  --load-settings "presets/machine.json;presets/process.json" \
  --load-filaments presets/filament.json \
  --export-3mf part.gcode.3mf --outputdir "$PWD/out" \
  part.stl
```

- `--slice 0` slices all plates. `--slice N` slices plate N only.
- `--arrange 1` puts the parts on the plate. Without it, the part keeps its
  model coordinates.
- `--orient 0` keeps the orientation of the model. Use `--orient 1` only when
  the user asks for automatic orientation.
- A 3MF input keeps its own plates and parts.

## Output

The command writes these files into `--outputdir`:

- `result.json`: `return_code` (0 is success), `error_string`, and for each
  plate the print time in seconds (`main_predication`), the time for each
  feature type, and the bounding box of each object.
- `plate_N.gcode`: the G-code. Its header has the estimated time, the layer
  count, and the filament length.
- The `--export-3mf` file: a project with the G-code in it. The user can open
  it in Bambu Studio, or send it to the printer.

The exit code is not 0 when the slice fails. Always read `error_string`. If there
is no `result.json`, the slice also failed.

## Check the G-code

A return code of 0 does not show that the settings are correct. Before you give
the file to the user, compare these comments in `plate_N.gcode` with the presets:

- `; layer_height`, `; curr_bed_type`, and `; printer_model`.
- `; machine_start_gcode`: it must start with the same text as the value in
  `machine.json`. Line breaks are written as `\n`.
- `total filament weight [g]`: a value of 0 shows that the filament preset is
  not complete.

The acceleration limits can be lower than in the preset. Bambu Studio applies
safe limits from `cli_config.json` when it slices from the command line.

## Limits

- Do not send a job to a printer. Give the user the `.gcode.3mf` file.
- When you report the result, give the print time, the layer count, the
  filament weight, and the presets that you used.
