# Runtime

This runtime provides a baseline automation flow for Zindi:
- discover competitions
- inspect challenge pages and infer likely task/metric/template
- auto-generate starter competition config files from inspection
- enrich per-competition configs with dataset metadata after download/prep
- enroll in a competition
- download competition files
- train a baseline model using template/config-driven defaults
- build a submission from sample submission
- validate and submit predictions

## Local secret setup

Create a local env file from the example:

```bash
cp runtime/.env.example runtime/.env
```

Then edit `runtime/.env` locally and add:

```env
ZINDI_USERNAME=...
ZINDI_PASSWORD=...
```

`runtime/.env` is gitignored and should never be committed.

## Usage

```bash
python3 runtime/main.py discover
python3 runtime/main.py inspect <competition-slug>
python3 runtime/main.py enroll <competition-slug>
python3 runtime/main.py download <competition-slug>
python3 runtime/main.py train <competition-slug>
python3 runtime/main.py run <competition-slug>
```

## Structure additions

- `runtime/challenges/` parses challenge pages and infers likely task/metric/template
- `runtime/templates/` contains baseline strategy templates
- `runtime/config/competitions/` contains optional per-competition overrides and auto-generated starter configs enriched by inspection and dataset metadata
- `runtime/storage/` stores inspection and run summaries
- `runtime/pipeline/submission.py` validates submission files before upload

## Notes

This is still a baseline intended primarily for CSV/tabular competitions. The `inspect` command is now lightweight and does not train models. Some Zindi pages may require selector updates if the site markup changes, and non-tabular workflows remain partial templates rather than full implementations.
