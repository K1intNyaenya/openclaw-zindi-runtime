# TOOLS.md - Local Notes

Skills define how tools work. This file is for local specifics and working conventions.

## Runtime Project Notes

### Current focus
- `runtime/` contains the Python orchestration system for Zindi-style workflows
- current baseline supports discovery, enrollment attempts, downloads, baseline training, and submission attempts
- current baseline is best suited to tabular CSV competitions

### Important local paths
- runtime entrypoint: `runtime/main.py`
- orchestration: `runtime/orchestrator.py`
- Zindi client: `runtime/zindi_client.py`
- pipeline: `runtime/pipeline/`
- artifacts: `runtime/artifacts/`
- local env example: `runtime/.env.example`
- local secrets file (gitignored): `runtime/.env`

### Secret handling
- prefer environment variables
- allow local `runtime/.env`
- never put credentials in tracked markdown or source files

## Tooling Preferences

### Python / ML
Default toolbox:
- pandas
- numpy
- scikit-learn
- lightgbm
- xgboost
- catboost

### Deep learning
Use only when justified by task type or measurable lift:
- PyTorch
- TensorFlow / Keras

### Optimization
- Optuna for structured hyperparameter search
- simple deterministic baselines before broad search

### Evaluation / analysis
- sklearn metrics
- feature importance
- permutation importance
- SHAP when useful and affordable
- error analysis by subgroup when possible

## Model Selection Heuristics

### Tabular binary classification
Prefer starting with:
- CatBoost
- LightGBM
- XGBoost

### Tabular regression
Prefer starting with:
- CatBoostRegressor
- LightGBMRegressor
- XGBoostRegressor

### Text-heavy tabular
Start with:
- TF-IDF + linear baseline
- then tree models on engineered features if warranted

### Time series
Use temporal validation first. Do not use random CV blindly.

## Competition Workflow Reminder

When touching Zindi logic, verify these in order:
1. login / auth path
2. competition page parsing
3. rule / metric extraction
4. data download discovery
5. train/test/sample submission discovery
6. validation strategy
7. submission validation

## Local TODO Themes

Good future upgrades:
- challenge instruction scraping
- inference layer for metric/task/template selection
- template files for competition archetypes
- competition-specific override configs
- submission throttling and duplicate detection
- experiment tracking improvements
