# Pet Asset Archive

Design assets, sprite sheets, and validation records for pets. This archive does not indicate which pet is currently installed or active in an application.

## Existing Run

Run directory: [20260714-210258-mux](runs/20260714-210258-mux/).

| Contents | Location |
| --- | --- |
| Creation request | [pet_request.json](runs/20260714-210258-mux/pet_request.json) |
| Final extended sprite sheet | [spritesheet-extended.webp](runs/20260714-210258-mux/final/spritesheet-extended.webp) |
| Sheet metadata | [spritesheet-extended.json](runs/20260714-210258-mux/final/spritesheet-extended.json) |
| Validation results | [validation-extended.json](runs/20260714-210258-mux/final/validation-extended.json) |
| Sheet preview | [contact-sheet-extended.png](runs/20260714-210258-mux/qa/contact-sheet-extended.png) |
| Production and review records | [qa/](runs/20260714-210258-mux/qa/) |

Resource paths in archived records are relative to their run directory. Use a new run directory for new work to avoid overwriting earlier deliverables.

## Original Generation and Installation Workflow

The following preserves the original Codex v2 workflow used by this project. Paths and installation commands describe that environment; follow the current pet tooling instructions when producing or installing a new pet.

### Deliverables

An installable v2 pet consists of:

```text
<pet-id>/
├── pet.json
└── spritesheet.webp
```

`pet.json` declares `spriteVersionNumber: 2`. The transparent sprite sheet has 8 columns and 11 rows, with 192 × 208 pixel cells and a total size of 1536 × 2288 pixels.

The first nine rows contain regular animations: idle, left/right dragging runs, waving, jumping, failed, waiting, running, and review. The final two rows contain 16 clockwise look directions. An 8 × 9 animation sheet is an intermediate review artifact, not the complete installation sheet.

### Original Environment Paths

`${CODEX_HOME:-$HOME/.codex}` uses `CODEX_HOME` when set, otherwise `$HOME/.codex`.

| Purpose | Original location |
| --- | --- |
| Codex data root | `${CODEX_HOME:-$HOME/.codex}` |
| Pet generation specification and tools | `${CODEX_HOME:-$HOME/.codex}/skills/hatch-pet/` |
| Image generation instructions | `${CODEX_HOME:-$HOME/.codex}/skills/.system/imagegen/` |
| Temporary generated images | `${CODEX_HOME:-$HOME/.codex}/generated_images/` |
| Installed custom pet | `${CODEX_HOME:-$HOME/.codex}/pets/<pet-id>/` |

Selected generated images are copied into the run archive. The production output directory is chosen with `--output-dir`; this project uses:

```text
$PROJECT_ROOT/codex-pet/runs/<YYYYMMDD-HHMMSS>-<pet-id>/
```

`$PROJECT_ROOT` means this repository's root. A production directory and an installation directory serve different purposes. In the original workflow, the application reads the paired files from its pet installation directory.

### Generation Steps

1. **Define the pet.** Choose its ID, display name, description, visual style, and reference image. If there is no reference, create a canonical base image to guide every animation.
2. **Create a run directory.** Save the request, prompts, references, outputs, and QA records under `codex-pet/runs/`. Produce intermediate files here rather than in the installation directory.
3. **Generate and review nine animation rows.** Keep silhouette, face, materials, colors, and props consistent. Mirror `running-right` into `running-left` only when doing so preserves identity and prop meaning. Check frame counts, cropping, backgrounds, connected shapes, and continuity.
4. **Generate and review 16 look directions.** Establish up, screen-right, down, and screen-left anchors, then produce two rows of eight clockwise directions. Express direction through natural head, eye, body, or accessory motion rather than rotating the whole image.
5. **Assemble, clean, and validate.** The original `hatch-pet` tools assemble an 8 × 11 sheet. Apply transparency/chroma cleanup once to the final sheet. Check dimensions, v2 structure, animation previews, look continuity, and an independent direction-semantics review. Resolve blocking issues before packaging.
6. **Install.** Place the validated sheet and matching `pet.json` together in the installation directory. Appearance or motion changes require reassembly and validation of the complete sheet before replacement.

### Run Directory Structure

```text
codex-pet/runs/<timestamp>-<pet-id>/
├── pet_request.json          # Name, description, style, chroma key
├── imagegen-jobs.json        # Generation jobs and dependencies
├── references/               # User reference, canonical base, layout guides
├── prompts/                  # Prompts for individual jobs
├── decoded/                  # Selected generated images and animation strips
├── frames/                   # Extracted animation frames
├── qa/                       # Contact sheets, previews, review reports
└── final/                    # Final sheets and validation metadata
```

After installation, retain at least `final/spritesheet-extended.webp`, `final/validation-extended.json`, and key QA reports. Prompts, layout guides, strips, individual frames, and intermediate 8 × 9 sheets can be cleaned up when no longer needed for diagnosis.

### Installation Format and Commands

Minimal `pet.json`:

```json
{
  "id": "<pet-id>",
  "displayName": "<display name>",
  "description": "<one-sentence description>",
  "spriteVersionNumber": 2,
  "spritesheetPath": "spritesheet.webp"
}
```

The original installation commands, after validating the final sheet:

```bash
PET_ID="<pet-id>"
RUN_DIR="$PROJECT_ROOT/codex-pet/runs/<run-directory>"
PET_DIR="${CODEX_HOME:-$HOME/.codex}/pets/$PET_ID"

mkdir -p "$PET_DIR"
cp "$RUN_DIR/final/spritesheet-extended.webp" "$PET_DIR/spritesheet.webp"
```

Write the matching `pet.json` to `$PET_DIR/pet.json`. Update both files together.

### Updates and Removal

For an update, preserve the earlier run for reference, generate and validate a new complete sheet in a new run directory, then replace the paired installation files.

The original removal command deletes only the selected installation directory, leaving archived runs and other pets intact:

```bash
rm -rf "${CODEX_HOME:-$HOME/.codex}/pets/<pet-id>"
```

If changes are not immediately visible, the original workflow suggests reloading the Codex window or restarting the relevant task.
