"""Cloud environment: heterogeneous VMs + online task arrival (Gym-style API, no gym dependency)."""
import numpy as np

# 8 heterogeneous VMs (MIPS, power in W) : low / medium / high capacity
VM_MIPS  = np.array([500, 500, 1000, 1000, 1500, 1500, 2000, 2000], dtype=float)
VM_POWER = np.array([ 50,  50,   90,   90,  140,  140,  220,  220], dtype=float)
M = len(VM_MIPS)
AVG_MIPS = VM_MIPS.mean()
CAPACITY = VM_MIPS.sum()

def generate_workload(n=500, load=0.8, seed=0, bursty=True, kmin=1.5, kmax=4.0):
    """Input workload. Columns: arrival, length(MI), deadline, type(0=IO,1=CPU)."""
    rng = np.random.default_rng(seed)
    typ = rng.integers(0, 2, n)
    length = np.where(typ == 0, rng.uniform(500, 3000, n), rng.uniform(3000, 9000, n))
    base_rate = load * CAPACITY / 3875.0              # tasks/sec for requested load
    mult = np.ones(n)
    if bursty:                                         # alternate quiet / burst phases (blocks of 50)
        blocks = rng.choice([0.5, 1.5], size=(n + 49) // 50)
        mult = np.repeat(blocks, 50)[:n]
    inter = rng.exponential(1.0 / (base_rate * mult))  # Poisson arrivals
    arrival = np.cumsum(inter)
    k = rng.uniform(kmin, kmax, n)
    deadline = arrival + 3.0 + k * length / AVG_MIPS
    return np.stack([arrival, length, deadline, typ], 1)

class Cluster:
    def reset(self):
        self.ready = np.zeros(M); self.busy = np.zeros(M)
    def assign(self, task, j):
        arr, ln, dl, _ = task
        start = max(arr, self.ready[j]); ex = ln / VM_MIPS[j]; fin = start + ex
        self.ready[j] = fin; self.busy[j] += ex
        return dict(vm=j, start=start, exec=ex, finish=fin, wait=start - arr,
                    energy=VM_POWER[j] * ex, viol=float(fin > dl))

def summarize(records, tasks):
    fin = np.array([r['finish'] for r in records]); ex = np.array([r['exec'] for r in records])
    t0 = tasks[:, 0].min(); mk = fin.max() - t0
    return dict(makespan=mk,
                utilization=100 * ex.sum() / (M * mk),
                throughput=len(records) / mk,
                wait=np.mean([r['wait'] for r in records]),
                sla_viol=100 * np.mean([r['viol'] for r in records]),
                energy=sum(r['energy'] for r in records) / 1000.0)  # kJ

class CloudSchedEnv:
    """State = [task length, deadline slack] + per-VM [backlog, speed, power, est. completion time]
       Action = VM index for the current task. Reward = w_u*U - w_d*delay - w_e*energy - w_s*SLA."""
    W = dict(u=0.1, d=0.5, e=0.2, s=0.5)
    state_dim = 2 + 4 * M
    n_actions = M
    def __init__(self, n=500): self.n = n; self.c = Cluster(); self.kmin, self.kmax = 1.5, 4.0
    def reset(self, load=0.8, seed=0, tasks=None):
        self.tasks = generate_workload(self.n, load, seed, kmin=self.kmin, kmax=self.kmax) if tasks is None else tasks
        self.c.reset(); self.i = 0; self.records = []
        return self._state()
    def _state(self):
        arr, ln, dl, _ = self.tasks[self.i]
        backlog = np.maximum(0, self.c.ready - arr)
        est = backlog + ln / VM_MIPS
        s = np.concatenate([[ln / 8000, (dl - arr) / 20],
                            np.clip(backlog / 10, 0, 3), VM_MIPS / 2000, VM_POWER / 220,
                            np.clip(est / 10, 0, 3)])
        return s.astype(np.float32)
    def step(self, a):
        task = self.tasks[self.i]
        busy_frac = np.mean(self.c.ready > task[0])               # U_t : fraction of busy VMs
        r = self.c.assign(task, a); self.records.append(r)
        resp = (r['wait'] + r['exec']) / 3.2                       # normalised delay
        en = r['energy'] / 400.0                                   # normalised energy
        W = self.W
        reward = W['u'] * busy_frac - W['d'] * resp - W['e'] * en - W['s'] * r['viol']
        self.i += 1; done = self.i >= self.n
        return (None if done else self._state()), reward, done

def generate_shift_workload(seed=0, n1=200, n2=300, load1=0.4, load2=1.3):
    """Calm phase, then a sudden heavy phase."""
    t1 = generate_workload(n1, load1, seed, bursty=False)
    t2 = generate_workload(n2, load2, seed + 1, bursty=False)
    t2[:, 0] += t1[-1, 0]      # start the heavy phase after the calm phase
    t2[:, 2] += t1[-1, 0]      # shift deadlines too
    return np.vstack([t1, t2])

# ---- harder scenario: energy-skewed fleet (fast VMs cost far more energy per MI) + widely mixed deadlines ----
HARD = dict(power=[20, 20, 50, 50, 110, 110, 220, 220], kmin=1.2, kmax=10.0, train_loads=(0.6, 1.1), val_loads=(0.7, 0.9, 1.1))
def use_scenario(name):
    """'std' (default fleet) or 'hard'. Mutates VM_POWER in place so every module sees it."""
    VM_POWER[:] = HARD['power'] if name == 'hard' else [50, 50, 90, 90, 140, 140, 220, 220]
    return (HARD['kmin'], HARD['kmax']) if name == 'hard' else (1.5, 4.0)
