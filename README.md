# Vocalis Analyzer

> Status: under development (course project).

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

Use an **isolated vocal recording**. Full songs with instruments give unreliable results.
## Development and testing
## Limitations
## License
MIT, see [LICENSE](LICENSE).