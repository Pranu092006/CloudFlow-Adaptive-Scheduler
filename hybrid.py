"""Hybrid DRL-GA-PSO scheduler (paper Sections 4-5, Table 5 parameters).
Per window of W tasks:  1) DQN rolls out greedy decisions (seed)  2) GA evolves a population seeded with it
(tournament selection, single-point crossover, mutation, elitism)  3) PSO refines the GA population  4) best solution
by the SAME cost used by the existing GA/PSO baselines (delay + energy + SLA)  5) allocate and move to next window.
Reuses core.baselines._cost, so all algorithms optimise an identical objective."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'core'))   # your original modules import each other as top-level
import baselines as B
from env import Cluster, CloudSchedEnv

class Cancelled(Exception): pass

def dqn_rollout(q, tasks, s, wn, ready):
    env = CloudSchedEnv(1); env.tasks = tasks
    tmp = Cluster(); tmp.ready = ready.copy(); tmp.busy = np.zeros(B.M); env.c = tmp
    out = np.zeros(wn, int)
    for k in range(wn):
        env.i = s + k
        a = int(np.argmax(q.forward(env._state()[None])[0])); out[k] = a; tmp.assign(tasks[s + k], a)
    return out

def ga_seeded(ready0, arr, ln, dl, rng, seed_sol, P=50, G=30, pc=0.8, pm=0.1):
    M, Wn = B.M, len(arr)
    pop = rng.integers(0, M, (P, Wn)); pop[0] = seed_sol
    for i in range(1, max(2, P // 5)):                       # DQN-neighbourhood individuals
        pop[i] = seed_sol; m = rng.random(Wn) < 0.15; pop[i][m] = rng.integers(0, M, m.sum())
    for _ in range(G):
        f = B._cost(ready0, arr, ln, dl, pop); order = np.argsort(f); elite = pop[order[:2]].copy()
        t = rng.integers(0, P, (P, 3)); par = pop[t[np.arange(P), f[t].argmin(1)]]        # tournament k=3
        kids = par.copy(); cut = rng.integers(1, max(2, Wn), P)
        for i in range(0, P - 1, 2):
            if rng.random() < pc: kids[i, cut[i]:], kids[i + 1, cut[i]:] = par[i + 1, cut[i]:], par[i, cut[i]:]
        mut = rng.random(kids.shape) < pm; kids[mut] = rng.integers(0, M, mut.sum()); kids[:2] = elite
        pop = kids
    f = B._cost(ready0, arr, ln, dl, pop); order = np.argsort(f)
    return pop[order], f[order]

def pso_refine(ready0, arr, ln, dl, rng, ga_pop, S=40, G=20, w=0.7, c1=1.5, c2=1.5):
    M, Wn = B.M, len(arr); dec = lambda z: np.clip(z.astype(int), 0, M - 1)
    x = rng.uniform(0, M, (S, Wn)); k = min(S, len(ga_pop)); x[:k] = ga_pop[:k] + rng.uniform(0, 0.99, (k, Wn))   # GA output as particles
    v = np.zeros_like(x); pb = x.copy(); pf = B._cost(ready0, arr, ln, dl, dec(x)); g = pb[pf.argmin()].copy(); gf = pf.min()
    for _ in range(G):
        v = w * v + c1 * rng.random(x.shape) * (pb - x) + c2 * rng.random(x.shape) * (g - x); x = np.clip(x + v, 0, M - 1e-6)
        f = B._cost(ready0, arr, ln, dl, dec(x)); imp = f < pf; pb[imp], pf[imp] = x[imp], f[imp]
        if pf.min() < gf: gf = pf.min(); g = pb[pf.argmin()].copy()
    return dec(g), gf

def hybrid_sched(tasks, q, W=10, seed=0, progress=None, cancel=None):
    rng = np.random.default_rng(seed); c = Cluster(); c.reset(); recs = [None] * len(tasks); stats = dict(seed=0, ga=0, pso=0)
    for s in range(0, len(tasks), W):
        if cancel and cancel(): raise Cancelled()
        blk = tasks[s:s + W]; arr, ln, dl = blk[:, 0], blk[:, 1], blk[:, 2]; ready0 = c.ready.copy()
        seed_sol = dqn_rollout(q, tasks, s, len(blk), ready0)
        pop, fpop = ga_seeded(ready0, arr, ln, dl, rng, seed_sol)
        ga_best, ga_f = pop[0], fpop[0]
        pso_best, pso_f = pso_refine(ready0, arr, ln, dl, rng, pop)
        best = pso_best if pso_f < ga_f - 1e-12 else ga_best          # PSO result only replaces GA if strictly better
        stats['pso' if best is pso_best else 'ga'] += 1
        for i, j in enumerate(best): recs[s + i] = c.assign(blk[i], int(j))
        if progress: progress((s + len(blk)) / len(tasks))
    return recs
