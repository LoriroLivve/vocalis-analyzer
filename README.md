# Vocalis Analyzer

Desktop tool that analyzes an isolated vocal recording, turns the singing into
editable notes, and exports MIDI or VSQX for VOCALOID4. Works fully without AI models.

## Features
## Installation
## Usage example

Command line (no GUI needed):

```bash
uv run vocalis analyze my-vocal.wav --tempo 101   # creates my-vocal.vocalis
uv run vocalis export my-vocal.vocalis my-vocal.vsqx  # for VOCALOID4
uv run vocalis export my-vocal.vocalis my-vocal.mid   # MIDI
```

`analyze` does not replace an existing project file, because it may contain your edits.
Use `-o` to choose another file name, or `--overwrite` to replace it.

Use an **isolated vocal recording**. Full songs with instruments give unreliable results.
## Development and testing
## Limitations
## License
MIT, see [LICENSE](LICENSE).