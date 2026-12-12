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
  unless the user asks for other presets. The system preset `<name>` is the
  file `<name>.json`.

Each process and filament name ends with a printer code, such as
`@BBL A1M` for the A1 mini 0.4 nozzle. Use a process and a filament with the
code of the machine. A mismatch fails with return code -17.

## Command

The command line reads STL and 3MF. It does not read STEP (return code -6),
so export STL from the CAD tool. Make the `--outputdir` folder before you
slice: without it, `result.json` goes to the working directory. Use forward slashes in paths. Separate
the machine and process files with `;`.

```sh
P="C:/Program Files/Bambu Studio/resources/profiles/BBL"
"C:/Program Files/Bambu Studio/bambu-studio.exe" \
  --slice 0 --arrange 1 --orient 0 \
  --load-settings "$P/machine/Bambu Lab A1 mini 0.4 nozzle.json;$P/process/0.20mm Standard @BBL A1M.json" \
  --load-filaments "$P/filament/Bambu PLA Basic @BBL A1M.json" \
  --export-3mf part.gcode.3mf --outputdir out \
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

The exit code is 127 when the slice fails, and is 127 with no output files
when an option is not known. Always read `error_string`.

## Filament weight

With the system filament profiles, `total filament weight` in the G-code
header and `total_used_g` in `result.json` are 0, because the command line
does not resolve `filament_density` through the profile inheritance. The
`total filament volume [cm^3]` value is in mm³, not cm³.

Calculate the weight from the length:

    grams = length_mm × 2.405 mm² × density / 1000

2.405 mm² is the cross-section of 1.75 mm filament. Find the density in the
`@base` profile of the filament (for example, 1.26 g/cm³ for Bambu PLA Basic).

## Limits

- Do not send a job to a printer. Give the user the `.gcode.3mf` file.
- When you report the result, give the print time, the layer count, the
  filament weight, and the presets that you used.
