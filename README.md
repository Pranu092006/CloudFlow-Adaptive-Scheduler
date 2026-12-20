# CloudFlow – Desktop App for Adaptive Cloud Task Scheduling (DQN + GA + PSO)

Desktop front end for your existing project. Your Python scheduling code (`env.py`, `baselines.py`, `dqn.py`, trained `dqn_weights.pkl`)
is reused as-is inside `core/`; the app adds login, task/VM management, a run page, comparison charts, SQLite history and CSV export.

## Run it on Windows (no VS Code, no manual backend)
1. Install **Python 3.10 – 3.12** from python.org (tick **"Add python.exe to PATH"**).
2. Extract this folder anywhere (e.g. `C:\CloudFlow`).
3. Double-click **`START_CLOUDFLOW.bat`**. First run installs numpy, flask, pywebview (needs internet, ~1 min). Then the login window opens.
   The backend starts automatically in the background. Closing the window stops everything.
4. Register an account, go to **Tasks** → *Generate* (or upload `sample_data\full_input_tasks.csv`), then **Run Scheduling**.

### Optional: build `CloudFlow.exe` + desktop shortcut
Double-click **`build_windows.bat`** (needs internet once). Result: `dist\CloudFlow\CloudFlow.exe` and a Desktop shortcut.
Give faculty the whole `dist\CloudFlow` folder. Needs Microsoft Edge WebView2 (preinstalled on Windows 10/11).

## What is where
| File | Purpose |
|---|---|
| `app.py` | launcher: starts backend thread, opens the desktop window |
| `server.py` | Flask API (auth, VMs, tasks, run jobs, history, export) |
| `engine.py` | bridge to your algorithms (FCFS, Min-Min, GA, PSO, DQN) on user VMs/tasks |
| `hybrid.py` | NEW: DQN -> GA -> PSO pipeline (paper Sec. 4-5, Table 5 parameters) |
| `store.py` | SQLite: users (scrypt hashes), VMs, tasks, runs, per-task allocations |
| `static/index.html` | the whole UI (no internet needed) |
| `core/` | your original `env.py`, `baselines.py`, `dqn.py`, `dqn_weights.pkl` |
| `test_api.py` | automated API test: `python test_api.py` |

Data is stored in `%APPDATA%\CloudFlow\cloudflow.db` (log: `cloudflow.log`). CSV exports go to `Documents\CloudFlow_exports`.

## How the hybrid works (`hybrid.py`)
For each window of 10 tasks: (1) the DQN rolls out greedy decisions on the current cluster state; (2) a GA (pop 50, crossover 0.8, mutation 0.1,
tournament selection, elitism) starts from a population containing the DQN solution; (3) a PSO (40 particles, w 0.7, c1=c2 1.5) refines the GA population;
(4) the best solution under the same objective your GA/PSO baselines use (delay + energy + SLA) is allocated.

## Results – read this before your presentation
Measured with the app's own engine on **30 held-out workloads** (loads 0.5/0.8/1.0 x 10 seeds, 500 tasks, 8 VMs, mean):

| Algorithm | SLA viol. % | Avg wait s | Makespan s | Energy kWh | Utilization % |
|---|---|---|---|---|---|
| Hybrid DRL-GA-PSO | 10.68 | 3.02 | 385.5 | 0.0561 | 47.2 |
| GA | 10.77 | 3.04 | 385.5 | 0.0560 | 47.4 |
| PSO | 11.05 | 3.11 | 385.5 | 0.0560 | 47.7 |
| Min-Min | 12.15 | 3.25 | 386.2 | 0.0558 | 47.0 |
| DRL (DQN) | 13.48 | 3.72 | 391.7 | 0.0559 | 46.7 |
| FCFS | 14.68 | 3.12 | 390.6 | 0.0543 | 59.0 |

* The hybrid is **essentially tied with GA** (0.09 pt SLA difference; not shown to be significant). It is not the large improvement reported in the paper.
* The plain DQN is **worse than GA, PSO and Min-Min** (this matches your `docs/RESULTS.md`).
* FCFS has the best energy and utilization here. Makespan is almost identical for all algorithms.
* The paper's Table 6 numbers (520 ms, 560 kWh, 4.3 %) are **not produced by this code** (different scale: 8 VMs / 500 tasks here vs 50-500 VMs / 1000-10000 tasks in the paper). The app shows only what it computes. Suggested honest wording: the hybrid matches the best metaheuristic while using the DQN as a learned seed.

## Known limits
* DQN and Hybrid need **exactly 8 active VMs** (the checkpoint was trained for 8). FCFS/Min-Min/GA/PSO work with any VM count.
* The scheduling model uses CPU (MIPS), power, task length/arrival/deadline. VM memory/bandwidth and task memory are stored/editable but not used by the algorithms.
* No task *failure* model (the dashboard shows "deadline violations", not "failed tasks"). Energy = power x execution time, shown in kWh. Makespan is in seconds (ms available in the CSV).
* "Stop" stops after the current algorithm/window; stopped runs are not saved.
* Not included: PDF export, forgot-password, CloudSim Plus integration (your Java replay in `cloud-drl-scheduler\cloudsim` still works separately).
* One change to your code (in the copy only): `core/baselines.py::_ga` crashed when the last window had 1 task; fixed with `max(2, Wn)`.

## Troubleshooting
* `pip` fails: run `py -m pip install numpy flask pywebview` in a terminal and read the error. If the window does not open, the app falls back to your browser at http://127.0.0.1:8765.
* Startup errors show a message box and are logged to `%APPDATA%\CloudFlow\cloudflow.log`.

---

## System Architecture

The CloudFlow system consists of a desktop interface, Flask backend,
scheduling engine, optimization algorithms and SQLite database.

```mermaid
flowchart TD
    A[User] --> B[CloudFlow Desktop Application]
    B --> C[Flask Backend - server.py]
    C --> D[Scheduling Engine - engine.py]

    D --> E[Baseline Algorithms]
    D --> F[DQN Scheduler]
    D --> G[Hybrid DQN-GA-PSO]

    E --> H[Scheduling Results]
    F --> H
    G --> H

    H --> I[SQLite Database]
    I --> J[Dashboard and History]
    J --> K[Performance Comparison and CSV Export]

---

## Application Screenshots

### Login Page
![Login Page](screenshots/login.png)

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Task Management
![Task Management](screenshots/tasks.png)

### Virtual Machine Management
![Virtual Machines](screenshots/virtual-machines.png)

### Algorithm Comparison
![Algorithm Comparison](screenshots/algorithm-comparison.png)
