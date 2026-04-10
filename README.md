# OpenClaw Zindi Runtime Workspace

This repository is a structured workspace for building and operating an AI-driven data science assistant focused on Zindi competition automation and tabular model pipelines.

## Project Purpose

The workspace is built to:
- automate Zindi competition workflows: discover, inspect, enroll, download, train, and submit
- infer competition metadata and recommended runtime configuration from competition pages
- create a modular pipeline for dataset preparation, model training, validation, and submission generation
- keep competition artifacts, metadata, and summaries organized for repeatable experimentation

## Key Components

### `runtime/`
This is the main automation engine.
- `main.py`: CLI entrypoint for runtime commands
- `orchestrator.py`: orchestrates competition inspection, data preparation, training, and submission
- `zindi_client.py`: handles Zindi login, competition listing, enrollment, file download, and submission
- `pipeline/`: dataset preparation, model training, evaluation, submission creation
- `templates/`: base runtime templates for common problem types
- `config/competitions/`: per-competition YAML overrides and auto-generated inferred configs
- `storage/`: persists inspection and run summaries
- `artifacts/`: stores downloaded data, inspection output, and run output
- `requirements.txt`: Python dependencies for the runtime

### Project Documentation
- `AGENTS.md`: workspace mission and operating rules for the AI assistant
- `BOOTSTRAP.md`: initial workspace bootstrap guidance
- `SOUL.md`: project philosophy and working style
- `USER.md`: user profile and interaction preferences

## Runtime Workflow

The runtime is designed to support a typical Zindi competition lifecycle:

1. discover competitions
2. inspect a competition and infer task/metric/template
3. enroll in the competition
4. download competition data files
5. prepare the dataset and infer train/test metadata
6. train a baseline model
7. generate a submission file
8. validate and optionally submit the prediction

## Available CLI Commands

Run these from the repository root using `python3 runtime/main.py`.

```bash
python3 runtime/main.py discover
python3 runtime/main.py inspect <competition-slug>
python3 runtime/main.py enroll <competition-slug>
python3 runtime/main.py download <competition-slug>
python3 runtime/main.py train <competition-slug>
python3 runtime/main.py submit <competition-slug> <submission.csv>
python3 runtime/main.py run <competition-slug>
```

## Core Runtime Logic

### Competition inspection
- `runtime/challenges/parser.py` parses HTML from competition pages
- extracts title, task candidates, metric candidates, submission hints, and rule hints
- outputs summaries in `runtime/artifacts/inspections/<competition-slug>`

### Configuration generation
- `runtime/config/generator.py` builds or enriches YAML configs for competitions
- `runtime/templates/` contains base templates such as `tabular_regression`, `tabular_binary`, `tabular_multiclass`, `text_classification`, `vision_classification`, and `time_series_basic`
- inferred configs merge template defaults with competition-specific hints and dataset metadata

### Data preparation
- `runtime/pipeline/data.py` reads `train.csv`, `test.csv`, and sample submissions
- detects ID and target columns automatically
- identifies categorical features and task type from training data
- aligns test columns with training features
- persists dataset metadata in each run directory

### Model training and evaluation
- `runtime/pipeline/train.py` and supporting modules handle model training
- `runtime/pipeline/ensemble.py` supports simple ensemble predictions
- `runtime/pipeline/evaluate.py` chooses metrics based on task type
- `runtime/pipeline/submission.py` validates output shape against sample submissions

### Zindi integration
- `runtime/zindi_client.py` logs in using `ZINDI_USERNAME`/`ZINDI_PASSWORD`
- supports authentication, competition listing, downloads, and submissions
- preserves artifacts from downloaded competition files and extracted archives

## Setup

1. Create or activate a Python environment.
2. Install dependencies:

```bash
python3 -m pip install -r runtime/requirements.txt
```

3. Copy example environment file and add credentials:

```bash
cp runtime/.env.example runtime/.env
```

4. Edit `runtime/.env` with valid Zindi credentials:

```env
ZINDI_USERNAME=your_username
ZINDI_PASSWORD=your_password
```

## Notes and Current Scope

- The runtime currently focuses on CSV/tabular competitions and supports baseline pipelines with tree-based models.
- Some Zindi page scraping behavior may need updates if the site markup changes.
- The workspace is intended to be a practical scaffold rather than a finished production submission engine.
- `runtime/artifacts/data` contains sample dataset structure for supported competitions.

## Useful Paths

- `runtime/artifacts/data/`: downloaded competition datasets
- `runtime/artifacts/inspections/`: auto-generated inspection summaries
- `runtime/artifacts/runs/`: model run summaries, dataset metadata, submissions
- `runtime/config/competitions/`: inferred competition-specific configs
- `runtime/templates/`: baseline runtime templates

## Recommended Next Steps

- add stronger validation and cross-validation logic for model training
- extend `runtime/challenges/infer.py` for more reliable task/metric inference
- add support for non-tabular competitions if needed
- keep `runtime/.env` local and out of version control
