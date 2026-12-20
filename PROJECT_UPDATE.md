# PROJECT UPDATE – CloudFlow

## 1. Project Overview

**Project Title:** AI-Based Adaptive Cloud Task Scheduling Using Deep Reinforcement Learning

CloudFlow is a desktop application designed to perform adaptive cloud task scheduling using Deep Reinforcement Learning and optimization algorithms.

The system integrates Deep Q-Network (DQN), Genetic Algorithm (GA), Particle Swarm Optimization (PSO), First Come First Serve (FCFS) and Min-Min scheduling techniques.

The application provides a graphical interface for managing cloud tasks and Virtual Machines, executing scheduling algorithms, comparing performance and maintaining experiment history.

## 2. Project Objectives

- Develop an adaptive cloud task scheduling system.
- Apply Deep Reinforcement Learning for intelligent VM selection.
- Integrate optimization algorithms to improve scheduling decisions.
- Compare different scheduling algorithms.
- Evaluate performance using execution time, energy consumption, resource utilization and SLA violations.
- Provide a user-friendly desktop application.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| NumPy | Numerical computation |
| Flask | Backend API |
| SQLite | Database management |
| HTML, CSS, JavaScript | Frontend interface |
| PyWebView | Desktop application window |
| DQN | Reinforcement learning |
| GA | Genetic optimization |
| PSO | Swarm optimization |

## 4. Algorithms Implemented

### 4.1 First Come First Serve (FCFS)
Schedules tasks according to their arrival order and assigns them to the VM that becomes available first.

### 4.2 Min-Min Algorithm
Uses a batch-based scheduling approach to select tasks based on minimum completion time.

### 4.3 Genetic Algorithm (GA)
Uses population-based optimization with:
- Tournament selection
- Single-point crossover
- Mutation
- Elitism

### 4.4 Particle Swarm Optimization (PSO)
Uses a population of particles to search for better task-to-VM assignments.

### 4.5 Deep Q-Network (DQN)
Uses a Q-network to learn VM selection decisions based on the current scheduling environment.

### 4.6 Hybrid DRL-GA-PSO
Combines three techniques:
1. DQN generates an initial scheduling solution.
2. GA evolves the candidate population.
3. PSO refines the GA population.
4. The best solution is selected using a shared objective involving delay, energy and SLA violations.

## 5. Application Development Updates

### Backend Development
- Implemented Flask-based backend.
- Added API endpoints for authentication and scheduling operations.
- Added task and VM management.
- Implemented scheduling execution and job status tracking.
- Added result retrieval and CSV export.

### Frontend Development
- Created a desktop application interface.
- Added login and registration pages.
- Added task management interface.
- Added VM management interface.
- Added scheduling execution and comparison views.
- Added dashboard and experiment history.

### Database Development
- Integrated SQLite database.
- Added user registration and session management.
- Added VM and task storage.
- Added scheduling run history.
- Added individual task allocation records.

### Hybrid Algorithm Development
- Integrated DQN with GA and PSO.
- Implemented window-based scheduling.
- Reused the existing GA/PSO optimization objective.
- Added cancellation and progress handling.

## 6. Performance Evaluation

The following results are documented from the application's existing benchmark: 30 held-out workloads, 500 tasks, 8 VMs, and different workload loads.

| Algorithm | SLA Violations (%) | Average Wait (s) | Makespan (s) |
|---|---:|---:|---:|
| Hybrid DRL-GA-PSO | 10.68 | 3.02 | 385.5 |
| GA | 10.77 | 3.04 | 385.5 |
| PSO | 11.05 | 3.11 | 385.5 |
| Min-Min | 12.15 | 3.25 | 386.2 |
| DRL (DQN) | 13.48 | 3.72 | 391.7 |
| FCFS | 14.68 | 3.12 | 390.6 |

**Observation:** The hybrid approach achieved the lowest SLA violation percentage in this benchmark and performed very close to GA. These results do not establish a statistically significant improvement over GA.

## 7. Current Implementation Status

| Module | Status |
|---|---|
| Desktop application launcher | Implemented |
| Login and registration | Implemented |
| Backend API | Implemented |
| Task management | Implemented |
| VM management | Implemented |
| FCFS scheduling | Implemented |
| Min-Min scheduling | Implemented |
| GA scheduling | Implemented |
| PSO scheduling | Implemented |
| DQN scheduling | Implemented |
| Hybrid DRL-GA-PSO | Implemented |
| SQLite database | Implemented |
| Scheduling history | Implemented |
| CSV export | Implemented |
| API smoke tests | Implemented |

## 8. Current Limitations

- DQN and Hybrid scheduling require exactly 8 active VMs because the trained checkpoint uses an 8-VM configuration.
- Memory and bandwidth values are stored and editable but are not currently used by the scheduling algorithms.
- The system uses deadline violations rather than a separate task failure model.
- CloudSim Plus integration is not included in this desktop application.
- PDF export and forgot-password functionality are not included.

## 9. Future Enhancements

- Improve the performance of the hybrid scheduling approach.
- Extend support for different VM configurations.
- Incorporate memory and bandwidth into scheduling decisions.
- Improve the user interface and visualization.
- Expand performance evaluation under different workload conditions.
- Explore additional optimization and reinforcement learning techniques.

## 10. Conclusion

CloudFlow integrates traditional scheduling algorithms, metaheuristic optimization and Deep Reinforcement Learning into a desktop-based cloud task scheduling application.

The system provides task and VM management, algorithm execution, performance comparison, experiment history and result export.

The project establishes a foundation for further research and development in intelligent and adaptive cloud resource scheduling.

---

**Project:** CloudFlow  
**Domain:** Cloud Computing and Artificial Intelligence  
**Core Concepts:** Deep Reinforcement Learning, Genetic Algorithm and Particle Swarm Optimization
