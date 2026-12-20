"""Classical schedulers run on the same Cluster model / same workloads."""
import numpy as np
from env import Cluster, M, VM_MIPS, summarize

def _online(tasks, pick):
    c = Cluster(); c.reset(); recs = []
    for i, t in enumerate(tasks):
        recs.append(c.assign(t, pick(c, t, i)))
    return recs

def random_sched(tasks, seed=0):
    rng = np.random.default_rng(seed); return _online(tasks, lambda c, t, i: rng.integers(M))
def round_robin(tasks):  return _online(tasks, lambda c, t, i: i % M)
def fcfs(tasks):         # FCFS: tasks in arrival order, go to the VM that becomes free first
    return _online(tasks, lambda c, t, i: int(np.argmin(c.ready)))
def least_loaded(tasks): return _online(tasks, lambda c, t, i: int(np.argmin(np.maximum(c.ready, t[0]))))
def mct(tasks):          # Minimum Completion Time (strong greedy heuristic)
    return _online(tasks, lambda c, t, i: int(np.argmin(np.maximum(c.ready, t[0]) + t[1] / VM_MIPS)))

def _batch(tasks, pick_min, W=10):
    c = Cluster(); c.reset(); recs = [None] * len(tasks)
    for s in range(0, len(tasks), W):
        idx = list(range(s, min(s + W, len(tasks))))
        while idx:
            best = []                                   # (best completion, vm) per task
            for i in idx:
                ct = np.maximum(c.ready, tasks[i][0]) + tasks[i][1] / VM_MIPS
                best.append((ct.min(), int(ct.argmin())))
            k = (np.argmin if pick_min else np.argmax)([b[0] for b in best])
            i = idx.pop(int(k)); recs[i] = c.assign(tasks[i], best[int(k)][1])
    return recs
def min_min(tasks): return _batch(tasks, True)
def max_min(tasks): return _batch(tasks, False)

BASELINES = {'Random': random_sched, 'RoundRobin': round_robin, 'FCFS': fcfs,
             'Min-Min': min_min, 'Max-Min': max_min, 'LeastLoaded': least_loaded, 'MCT': mct}


# ---------------- metaheuristic + energy-aware baselines (added) ----------------
from env import VM_POWER, CloudSchedEnv

def energy_aware(tasks):
    """Cheapest-energy VM that still meets the deadline; if none can, fall back to minimum completion time."""
    def pick(c, t, i):
        ct = np.maximum(c.ready, t[0]) + t[1] / VM_MIPS; ok = ct <= t[2]
        if ok.any(): return int(np.argmin(np.where(ok, VM_POWER * t[1] / VM_MIPS, np.inf)))
        return int(np.argmin(ct))
    return _online(tasks, pick)

def _cost(ready0, arr, ln, dl, assign):
    """Window cost of P candidate assignments = the negative of the DQN reward terms (delay, energy, SLA), so GA/PSO optimise the same objective."""
    P, Wn = assign.shape; ready = np.tile(ready0, (P, 1)); ix = np.arange(P); resp = np.zeros(P); en = np.zeros(P); viol = np.zeros(P)
    for i in range(Wn):
        vm = assign[:, i]; st = np.maximum(arr[i], ready[ix, vm]); ex = ln[i] / VM_MIPS[vm]; fin = st + ex
        ready[ix, vm] = fin; resp += fin - arr[i]; en += VM_POWER[vm] * ex; viol += fin > dl[i]
    w = CloudSchedEnv.W
    return (w['d'] * resp / 3.2 + w['e'] * en / 400.0 + w['s'] * viol) / Wn

def _windowed(tasks, solver, W=10, seed=0):
    rng = np.random.default_rng(seed); c = Cluster(); c.reset(); recs = [None] * len(tasks)
    for s in range(0, len(tasks), W):
        blk = tasks[s:s + W]; best = solver(c.ready.copy(), blk[:, 0], blk[:, 1], blk[:, 2], rng)
        for i, j in enumerate(best): recs[s + i] = c.assign(blk[i], int(j))
    return recs

def _ga(ready0, arr, ln, dl, rng, P=40, G=30, pc=0.8, pm=0.1):
    Wn = len(arr); pop = rng.integers(0, M, (P, Wn))
    for _ in range(G):
        f = _cost(ready0, arr, ln, dl, pop); order = np.argsort(f); elite = pop[order[:2]].copy()
        t = rng.integers(0, P, (P, 3)); win = t[np.arange(P), f[t].argmin(1)]; par = pop[win]          # tournament selection (k=3)
        kids = par.copy(); cut = rng.integers(1, max(2, Wn), P)   # CloudFlow fix: a final window with 1 task crashed (low>=high)
        for i in range(0, P - 1, 2):
            if rng.random() < pc: kids[i, cut[i]:], kids[i + 1, cut[i]:] = par[i + 1, cut[i]:], par[i, cut[i]:]   # single-point crossover
        mut = rng.random(kids.shape) < pm; kids[mut] = rng.integers(0, M, mut.sum()); kids[:2] = elite      # mutation + elitism
        pop = kids
    return pop[np.argmin(_cost(ready0, arr, ln, dl, pop))]

def _pso(ready0, arr, ln, dl, rng, P=30, G=30, w=0.7, c1=1.5, c2=1.5):
    Wn = len(arr); x = rng.uniform(0, M, (P, Wn)); v = np.zeros_like(x); dec = lambda z: np.clip(z.astype(int), 0, M - 1)
    pb = x.copy(); pf = _cost(ready0, arr, ln, dl, dec(x)); g = pb[pf.argmin()].copy(); gf = pf.min()
    for _ in range(G):
        v = w * v + c1 * rng.random(x.shape) * (pb - x) + c2 * rng.random(x.shape) * (g - x); x = np.clip(x + v, 0, M - 1e-6)
        f = _cost(ready0, arr, ln, dl, dec(x)); imp = f < pf; pb[imp], pf[imp] = x[imp], f[imp]
        if pf.min() < gf: gf = pf.min(); g = pb[pf.argmin()].copy()
    return dec(g)

def ga_sched(tasks):  return _windowed(tasks, _ga)
def pso_sched(tasks): return _windowed(tasks, _pso)
ALL = {**BASELINES, 'GA': ga_sched, 'PSO': pso_sched, 'EnergyAware': energy_aware}
