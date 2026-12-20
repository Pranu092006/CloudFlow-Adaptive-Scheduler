"""Bridge between the app and the EXISTING project code (core/env.py, core/baselines.py, core/dqn.py).
The existing modules keep the VM fleet in module globals (VM_MIPS, VM_POWER, M). To run on the user's VMs without editing
those files, we set those globals (in env and baselines) under a lock for the duration of a run."""
import os, sys, pickle, threading, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'core'))
import env as E, baselines as B
from dqn import QNet
from hybrid import hybrid_sched, Cancelled

HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = threading.Lock()
ALGOS = ['FCFS', 'Min-Min', 'GA', 'PSO', 'DRL (DQN)', 'Hybrid DRL-GA-PSO']
NEEDS_DQN = {'DRL (DQN)', 'Hybrid DRL-GA-PSO'}
DEFAULT_FLEET = [E.VM_MIPS.copy(), E.VM_POWER.copy()]     # the project's own 8-VM fleet (env.py), used as the starting VM list
_Q = None
def get_q():
    global _Q
    if _Q is None:
        _Q = QNet(E.CloudSchedEnv.state_dim, 8); _Q.p = pickle.load(open(os.path.join(HERE, 'core', 'dqn_weights.pkl'), 'rb'))
    return _Q

def _dqn(tasks, cancel):
    q = get_q(); e = E.CloudSchedEnv(len(tasks)); s = e.reset(tasks=tasks); d = False
    while not d:
        if cancel and cancel(): raise Cancelled()
        s, _, d = e.step(int(np.argmax(q.forward(s[None])[0])))
    return e.records

def metrics(recs, tasks):
    m = E.summarize(recs, tasks); ex = np.array([r['exec'] for r in recs])
    return dict(makespan_s=float(m['makespan']), makespan_ms=float(m['makespan'] * 1000), energy_kwh=float(m['energy'] / 3600.0),
                utilization=float(m['utilization']), sla_viol=float(m['sla_viol']), throughput=float(m['throughput']),
                wait_s=float(m['wait']), avg_exec_s=float(ex.mean()))

def validate(tasks, vms, algos):
    if not tasks: raise ValueError('No tasks selected. Add tasks first (Tasks page).')
    if not vms: raise ValueError('No VMs selected. Add or enable at least one VM (VMs page).')
    if not algos: raise ValueError('Select at least one algorithm.')
    bad = [a for a in algos if a not in ALGOS]
    if bad: raise ValueError('Unknown algorithm: ' + ', '.join(bad))
    if any(a in NEEDS_DQN for a in algos) and len(vms) != 8:
        raise ValueError(f'DRL and Hybrid use your trained DQN checkpoint, which was trained for exactly 8 VMs (you selected {len(vms)}). '
                         'Select 8 VMs, or choose FCFS / Min-Min / GA / PSO.')

def run(task_rows, vm_rows, algos, progress=None, cancel=None):
    """task_rows: dicts(arrival,length,deadline,ttype,id,name); vm_rows: dicts(mips,power_w,id,name). Returns list of result dicts."""
    validate(task_rows, vm_rows, algos)
    task_rows = sorted(task_rows, key=lambda r: (r['arrival'], r['id']))
    tasks = np.array([[r['arrival'], r['length'], r['deadline'], r['ttype']] for r in task_rows], float)
    notes = []
    mips = np.array([v['mips'] for v in vm_rows], float); power = np.array([v['power_w'] for v in vm_rows], float)
    if any(a in NEEDS_DQN for a in algos) and not (np.array_equal(mips, DEFAULT_FLEET[0]) and np.array_equal(power, DEFAULT_FLEET[1])):
        notes.append('DQN was trained on the default 8-VM fleet; on a modified fleet its decisions are out-of-distribution.')
    out = []
    with LOCK:
        saved = (E.M, E.VM_MIPS, E.VM_POWER, B.M, B.VM_MIPS, B.VM_POWER)
        E.M = B.M = len(vm_rows); E.VM_MIPS = B.VM_MIPS = mips; E.VM_POWER = B.VM_POWER = power
        try:
            for k, a in enumerate(algos):
                if cancel and cancel(): raise Cancelled()
                base = k / len(algos); span = 1 / len(algos); sub = (lambda f, b=base, sp=span: progress(b + sp * f)) if progress else None
                t0 = time.perf_counter()
                if a == 'DRL (DQN)': recs = _dqn(tasks, cancel)
                elif a == 'Hybrid DRL-GA-PSO': recs = hybrid_sched(tasks, get_q(), progress=sub, cancel=cancel)
                else: recs = {'FCFS': B.fcfs, 'Min-Min': B.min_min, 'GA': B.ga_sched, 'PSO': B.pso_sched}[a](tasks)
                ms = (time.perf_counter() - t0) * 1000
                alloc = []
                for i, r in enumerate(recs):
                    tr = task_rows[i]; vm = vm_rows[r['vm']]
                    alloc.append(dict(task_id=tr['id'], task=tr['name'], vm_id=vm['id'], vm=vm['name'], start=float(r['start']), finish=float(r['finish']),
                                      wait=float(r['wait']), exec=float(r['exec']), energy_j=float(r['energy']), violated=int(r['viol']), deadline=float(tasks[i][2])))
                out.append(dict(algorithm=a, metrics=metrics(recs, tasks), runtime_ms=ms, allocation=alloc, notes=notes))
                if progress: progress((k + 1) / len(algos))
        finally:
            E.M, E.VM_MIPS, E.VM_POWER, B.M, B.VM_MIPS, B.VM_POWER = saved
    return out
