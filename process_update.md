# CloudFlow – Project Development Process Update

## 1. Project Introduction

CloudFlow is an AI-based adaptive cloud task scheduling application developed using Python and Deep Reinforcement Learning.

The project focuses on assigning cloud computing tasks to Virtual Machines efficiently by combining reinforcement learning and optimization techniques.

## 2. Development Process

### Phase 1 – Project Setup
- Created the project directory structure.
- Set up the Python development environment.
- Organized the application into backend, frontend and core algorithm modules.
- Added dependency management through requirements.txt.

### Phase 2 – Scheduling Environment Development
- Developed the cloud scheduling environment.
- Defined heterogeneous Virtual Machines.
- Implemented workload generation.
- Added task arrival, execution time and deadline handling.
- Implemented scheduling performance calculations.

### Phase 3 – Traditional Scheduling Algorithms
Implemented baseline scheduling techniques:
- First Come First Serve (FCFS)
- Min-Min
- Max-Min
- Round Robin
- Least Loaded
- Minimum Completion Time (MCT)

### Phase 4 – Optimization Algorithms
- Implemented Genetic Algorithm (GA).
- Added population initialization.
- Implemented tournament selection.
- Added crossover and mutation.
- Implemented Particle Swarm Optimization (PSO).
- Added particle position and velocity updates.
- Integrated energy-aware scheduling.

### Phase 5 – Deep Reinforcement Learning
- Developed a Deep Q-Network using NumPy.
- Implemented a neural network with two hidden layers.
- Added experience replay.
- Implemented target network updates.
- Added epsilon-greedy action selection.
- Implemented reward-based learning.

### Phase 6 – Hybrid Scheduling Development
- Integrated DQN, GA and PSO.
- Used DQN to generate an initial scheduling solution.
- Applied GA to optimize candidate task assignments.
- Used PSO for further refinement.
- Selected the better solution based on the shared scheduling objective.

### Phase 7 – Backend Development
- Developed the Flask backend.
- Implemented user registration and authentication.
- Added task and VM management APIs.
- Added CSV task upload.
- Implemented scheduling execution endpoints.
- Added job progress and cancellation handling.
- Implemented scheduling result retrieval and CSV export.

### Phase 8 – Frontend Development
- Developed the HTML-based application interface.
- Created login and registration screens.
- Added dashboard functionality.
- Added task and VM management screens.
- Added algorithm selection and execution.
- Added scheduling result comparison.
- Added experiment history and result views.

### Phase 9 – Database Integration
- Integrated SQLite.
- Implemented user data storage.
- Added task and VM records.
- Stored scheduling runs and task allocations.
- Added dashboard and history data retrieval.

### Phase 10 – Testing and Validation
- Created API smoke tests.
- Tested user registration and login.
- Tested invalid task and VM inputs.
- Tested CSV upload and validation.
- Tested scheduling execution.
- Tested result retrieval and CSV export.
- Tested job cancellation and logout.

## 3. Current Project Workflow

```text
User Login
    |
    v
Dashboard
    |
    v
Task and VM Management
    |
    v
Upload / Add Tasks
    |
    v
Select Scheduling Algorithms
    |
    v
Execute Scheduling
    |
    v
Compare Algorithm Results
    |
    v
View Scheduling History
    |
    v
Export Results
```

## 4. Project Modules

| Module | Responsibility |
|---|---|
| app.py | Desktop application launcher |
| server.py | Flask backend and API |
| engine.py | Scheduling execution and coordination |
| hybrid.py | Hybrid DQN-GA-PSO scheduling |
| store.py | Database operations |
| core/env.py | Cloud scheduling environment |
| core/dqn.py | Deep Q-Network |
| core/baselines.py | Baseline and optimization algorithms |
| static/index.html | Frontend interface |
| test_api.py | API testing |

## 5. Performance Evaluation Metrics

The application supports evaluation using:

- Makespan
- Average waiting time
- SLA violation percentage
- Energy consumption
- Resource utilization
- Throughput

Actual experimental values should be recorded from completed scheduling runs.

## 6. Current Development Status

The uploaded project includes the desktop launcher, backend API, frontend interface, SQLite storage, scheduling algorithms, hybrid scheduling pipeline and API smoke tests.

## 7. Future Development Plans

- Improve hybrid scheduling performance.
- Support flexible VM configurations for reinforcement learning.
- Incorporate memory and bandwidth into scheduling decisions.
- Improve dashboard visualizations.
- Expand workload testing.
- Improve application packaging and deployment.
- Perform further comparative experiments.

## 8. Development History

| Stage | Development Activity |
|---|---|
| 1 | Project structure and environment setup |
| 2 | Cloud scheduling environment |
| 3 | Baseline scheduling algorithms |
| 4 | GA and PSO implementation |
| 5 | DQN implementation |
| 6 | Hybrid scheduling integration |
| 7 | Flask backend development |
| 8 | Frontend and desktop integration |
| 9 | SQLite database integration |
| 10 | API testing and validation |

*Note: This table represents the logical development stages, not verified historical Git commit dates.*

## 9. Conclusion

CloudFlow brings together cloud computing, Deep Reinforcement Learning and optimization algorithms in a desktop-based task scheduling application.

The development process integrates scheduling algorithms, backend services, frontend components and database functionality into a unified system.

Further development will focus on improving scheduling efficiency, expanding experimentation and enhancing the application's usability.

---

**Project Name:** CloudFlow  
**Project Domain:** Cloud Computing and Artificial Intelligence  
**Primary Techniques:** DQN, GA and PSO
