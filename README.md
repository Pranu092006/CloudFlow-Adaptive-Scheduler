# CloudFlow – Adaptive Cloud Task Scheduling Using Deep Reinforcement Learning

## Project Overview

CloudFlow is a desktop application for adaptive cloud task scheduling using Deep Reinforcement Learning and optimization algorithms.

The application integrates DQN (Deep Q-Network), Genetic Algorithm (GA), Particle Swarm Optimization (PSO), FCFS and Min-Min scheduling algorithms to allocate cloud tasks across Virtual Machines (VMs).

It provides a user interface for managing tasks and VMs, executing scheduling algorithms, comparing results and viewing scheduling history.

## Key Features

- User registration and login.
- Task and Virtual Machine management.
- CSV task dataset upload.
- Multiple scheduling algorithms.
- Hybrid DQN-GA-PSO scheduling approach.
- Scheduling performance comparison.
- Execution history and CSV export.
- SQLite database for storing application data.
- Desktop application interface.

## Algorithms Used

1. Deep Q-Network (DQN)
2. Genetic Algorithm (GA)
3. Particle Swarm Optimization (PSO)
4. First Come First Serve (FCFS)
5. Min-Min Scheduling
6. Hybrid DQN-GA-PSO

## Project Architecture

```text
CloudFlow/
│
├── app.py
├── server.py
├── engine.py
├── hybrid.py
├── store.py
├── requirements.txt
├── test_api.py
│
├── core/
│   ├── baselines.py
│   ├── dqn.py
│   ├── env.py
│   └── dqn_weights.pkl
│
├── static/
│   └── index.html
│
├── sample_data/
│   ├── sample_input_tasks.csv
│   └── full_input_tasks.csv
│
├── START_CLOUDFLOW.bat
└── build_windows.bat
```

## Technologies Used

- Python
- NumPy
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- PyWebView
- Deep Reinforcement Learning
- Genetic Algorithm
- Particle Swarm Optimization

## Installation and Execution

### Requirements

- Python 3.10–3.12
- Windows 10 or Windows 11

### Steps

1. Download or clone this repository.
2. Extract the project folder.
3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python app.py
```

Alternatively, double-click:

```text
START_CLOUDFLOW.bat
```

The application starts its backend automatically and opens the login interface.

## Project Documentation

- `PROJECT_UPDATE.md` – Technical implementation and development updates.
- `process_update.md` – Project development process and progress history.

## Project Status

The desktop application includes task and VM management, scheduling algorithms, a hybrid scheduling pipeline, result comparison and database-backed history.

Further improvements and testing can be documented as development progresses.

## Author

CloudFlow – Academic Major Project

**Domain:** Cloud Computing, Artificial Intelligence and Deep Reinforcement Learning
