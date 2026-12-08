# Provider Network Dashboard (built on CONTRACT v2.5, section 8)

Runs on the real model outputs (see `data/DATA_SOURCE.txt`).

## Run it on Windows (PowerShell)
```powershell
cd C:\Users\XxMor\ProviderDashboard
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```
Open the address it prints (usually http://localhost:8501). Stop with Ctrl+C.
(The sample files are already in `data/outputs`. To remake them: `.\.venv\Scripts\python.exe make_sample_outputs.py`, about 6 minutes.)

## Folder
- `app.py` - the dashboard: Inputs, KPIs (+ real-grid network map), Scenarios, RL comparison, Experiments, Report
- `make_sample_outputs.py` - Python stand-in that writes SAMPLE files with the contract's exact columns
- `data/pack/` - David's data pack (v2.5 contract) (real providers, real map, synthetic members)
- `data/outputs/` - kpi_monthly.csv, requests_log.csv, rl_training_log.csv
- `data/outputs/experiments/` - monte_carlo, sensitivity, compare_runs, optimization, calibration
- `data/scenario_settings.csv` - saved scenarios (Diego owns the real one): scenario, description, exitOn, exitGroup, exitDay, growthPct, backgroundShare
- `data/DATA_SOURCE.txt` - `sample` or `model` (controls the yellow SAMPLE banner)
- `CONTRACT_v2.5.md` - the team contract

## Switching to the real model results
1. Copy the model's files into `data/outputs/` (same names as in contract section 8).
2. Put the word `model` in `data/DATA_SOURCE.txt`.
3. Policy values in the files must be BASELINE, EARLIEST_SLOT, QTABLE, PPO (shown as Nearest provider, Earliest appointment, Q-learning, PPO).
4. Scenario names must be exactly: baseline, exit_pinecrest, exit_westchester, growth_20, exit_pinecrest_growth_20 (contract section 8) and match `scenario` in `data/scenario_settings.csv`.
5. `optimization.csv` columns: iteration, apptsPerWeekScale, networkAnalysts, gapThreshold, recruitSuccess, total_cost, realized_access_after_exit, feasible (the dashboard minimizes total_cost among feasible rows).
6. `WAIT_UNIT` in `app.py` is "business days" (contract v2.5). The realized_access caption on the KPIs tab uses the v2.5 definition.

## Optional columns the dashboard uses if present
- `monte_carlo.csv`: `realized_access_higher`, `realized_access_standard` (equity check over all seeds)
