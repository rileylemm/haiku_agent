# Haiku Perfectionist

Local-only CLI app that demonstrates a self-correcting loop (generate → validate → critique → revise → repeat) using a tiny Ollama instruct model.

- Default model: `gemma:2b-instruct` (configurable)
- Deterministic validators in Python (no network calls beyond local Ollama)
- Logs every run to a timestamped JSON file under `runs/`

## Quickstart

1) Install [Ollama](https://ollama.com/). Start the server:

```bash
ollama serve
```

2) Pull a small instruct model (default used by this tool):

```bash
ollama pull gemma:2b-instruct
```

3) Install this package (editable):

```bash
pip install -e .
```

4) Run the CLI:

```bash
poetry-agent --theme "first snowfall" --verbose
```

## Usage

```bash
poetry-agent --theme "first snowfall" [--model gemma:2b-instruct] [--max-iters 6] [--temperature 0.3] [--verbose] [--json] [--out-dir ./runs]
```

- **--theme**: the haiku theme (required)
- **--model**: Ollama model name (default `gemma:2b-instruct`)
- **--max-iters**: maximum self-correction iterations (default 6)
- **--temperature**: model sampling temperature (default 0.3)
- **--verbose**: print iteration failures as they occur
- **--json**: also print a compact JSON summary to stdout
- **--out-dir**: where to write the run JSON log (default `./runs`)

On success, the final haiku is printed to stdout. A JSON log is always written.

## How it works

1. Generate a haiku constrained to 3 lines, 5–7–5 syllables, with a seasonal cue.
2. Validate with deterministic Python checks:
   - exactly 3 non-empty lines
   - syllable pattern 5–7–5 (heuristic syllable counter)
   - seasonal cue (from `data/seasons.json`)
   - theme relevance (token overlap after removing `data/stopwords.txt`)
3. If validation fails, prompt the model with the failed rules, asking for a corrected version.
4. Repeat until pass or `--max-iters` reached.

## Limitations

- The syllable counter is heuristic; English has many exceptions. Failures may
  occur even for good haiku. The loop typically corrects quickly with a small
  instruct model.

## Development

Project structure:

```
haiku-perfectionist/
  README.md
  pyproject.toml
  requirements.txt
  poetry_agent/
    __init__.py
    cli.py
    loop.py
    ollama_client.py
    prompts.py
    validators.py
    store.py
  data/
    seasons.json
    stopwords.txt
  runs/  # created at runtime
```

## Smoke Test

### 1) Pull the model

```bash
ollama pull gemma:2b-instruct
```

### 2) Run a verbose session

```bash
poetry-agent --theme "first snowfall" --verbose --json
```

Expected output (will vary):

```
[iter 1] validation failed: Syllable pattern [6, 8, 6] != [5, 7, 5]., Insufficient theme overlap.
[iter 2] validation failed: Insufficient theme overlap.
crisp air, roofs white
snow hushes the narrow street
footprints bloom at dawn
{"success": true, "theme": "first snowfall", "model": "gemma:2b-instruct", "attempts": 3, "out_file": "runs/20240101T000000Z.json"}
```

### 3) Inspect the JSON log

A snippet of `runs/<timestamp>.json`:

```json
{
  "theme": "first snowfall",
  "model": "gemma:2b-instruct",
  "params": {"max_iters": 6, "temperature": 0.3, "verbose": true},
  "attempts": [
    {
      "iteration": 1,
      "poem": "white roofs and lamplight\nsnow hush covers the road\nlate bus sighs through frost",
      "failed_rules": [
        "Syllable pattern [6, 8, 6] != [5, 7, 5].",
        "Insufficient theme overlap."
      ],
      "syllables": [6, 8, 6],
      "critique": ""
    }
  ],
  "final_poem": "crisp air, roofs white\nsnow hushes the narrow street\nfootprints bloom at dawn",
  "success": true,
  "started_at": "2024-01-01T00:00:00.000000",
  "ended_at": "2024-01-01T00:00:01.500000",
  "duration_seconds": 1.5
}
``` 