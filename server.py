"""Flask backend (runs in a background thread inside the desktop app). JSON API + serves static/index.html."""
import os, io, csv, threading, uuid, time
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory, g
import numpy as np
import store, engine
from env import generate_workload

HERE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(HERE, 'static'))
JOBS = {}

def auth(f):
    @wraps(f)
    def w(*a, **k):
        tok = (request.headers.get('Authorization') or '').replace('Bearer ', '')
        u = store.user_for(tok) if tok else None
        if not u: return jsonify(error='Please log in again.'), 401
        g.user, g.token = u, tok; return f(*a, **k)
    return w

@app.errorhandler(ValueError)
def bad(e): return jsonify(error=str(e)), 400
@app.errorhandler(Exception)
def boom(e):
    import traceback; traceback.print_exc(); return jsonify(error=f'Server error: {e}'), 500

@app.get('/')
def index(): return send_from_directory(app.static_folder, 'index.html')
@app.get('/api/health')
def health(): return jsonify(ok=True)

# ---- auth ----
@app.post('/api/register')
def register():
    d = request.get_json(force=True); store.register(d.get('username'), d.get('password'))
    tok, u = store.login(d.get('username'), d.get('password')); return jsonify(token=tok, user=u)
@app.post('/api/login')
def login():
    d = request.get_json(force=True); tok, u = store.login(d.get('username'), d.get('password')); return jsonify(token=tok, user=u)
@app.post('/api/logout')
@auth
def logout(): store.logout(g.token); return jsonify(ok=True)
@app.get('/api/me')
@auth
def me(): return jsonify(user=g.user)

# ---- VMs ----
def _num(d, k, lo=None, label=None, required=True):
    try: v = float(d.get(k))
    except (TypeError, ValueError): raise ValueError(f'{label or k} must be a number.')
    if lo is not None and v <= lo: raise ValueError(f'{label or k} must be greater than {lo}.')
    return v
def _vm(d):
    name = (d.get('name') or '').strip()
    if not name: raise ValueError('VM name is required.')
    return (name, _num(d, 'mips', 0, 'CPU capacity (MIPS)'), _num(d, 'memory_gb', 0, 'Memory (GB)'), _num(d, 'bandwidth_mbps', 0, 'Bandwidth (Mbps)'), _num(d, 'power_w', 0, 'Power (W)'))
@app.get('/api/vms')
@auth
def vms_list():
    rows = store.q('SELECT * FROM vms WHERE user_id=? ORDER BY vm_id', (g.user['user_id'],))
    last = store.q('SELECT run_id FROM runs WHERE user_id=? ORDER BY run_id DESC LIMIT 1', (g.user['user_id'],), one=True)
    use = {}
    if last:   # allocation/utilisation of each VM in the most recent run
        mk = store.q('SELECT makespan_s, algorithm, batch_id FROM runs WHERE run_id=?', (last['run_id'],), one=True)
        for r in store.q('SELECT vm_id, COUNT(*) n, SUM(exec) busy FROM allocations WHERE run_id=? GROUP BY vm_id', (last['run_id'],)):
            use[r['vm_id']] = dict(tasks=r['n'], util=100 * r['busy'] / mk['makespan_s'] if mk['makespan_s'] else 0)
        for v in rows: v.update(last_run=mk['algorithm'])
    for v in rows: v.update(use.get(v['vm_id'], dict(tasks=0, util=0.0)))
    return jsonify(vms=rows)
@app.post('/api/vms')
@auth
def vms_add():
    a = _vm(request.get_json(force=True)); i = store.ex('INSERT INTO vms(user_id,name,mips,memory_gb,bandwidth_mbps,power_w) VALUES(?,?,?,?,?,?)', (g.user['user_id'], *a)); return jsonify(id=i)
@app.put('/api/vms/<int:i>')
@auth
def vms_edit(i):
    d = request.get_json(force=True)
    if 'active' in d and len(d) == 1: store.ex('UPDATE vms SET active=? WHERE vm_id=? AND user_id=?', (1 if d['active'] else 0, i, g.user['user_id']))
    else: store.ex('UPDATE vms SET name=?,mips=?,memory_gb=?,bandwidth_mbps=?,power_w=? WHERE vm_id=? AND user_id=?', (*_vm(d), i, g.user['user_id']))
    return jsonify(ok=True)
@app.delete('/api/vms/<int:i>')
@auth
def vms_del(i): store.ex('DELETE FROM vms WHERE vm_id=? AND user_id=?', (i, g.user['user_id'])); return jsonify(ok=True)

# ---- tasks ----
def _task(d):
    name = (d.get('name') or '').strip()
    arr, ln, dl = _num(d, 'arrival', None, 'Arrival time'), _num(d, 'length', 0, 'Length (MI)'), _num(d, 'deadline', None, 'Deadline')
    mem = float(d.get('memory_gb') or 0); tt = 0.0 if str(d.get('ttype', 1)).strip().lower() in ('0', 'io', 'i/o', '0.0') else 1.0
    if arr < 0: raise ValueError('Arrival time cannot be negative.')
    if dl <= arr: raise ValueError('Deadline must be later than the arrival time.')
    if mem < 0: raise ValueError('Memory requirement cannot be negative.')
    return name, arr, ln, dl, mem, tt
@app.get('/api/tasks')
@auth
def tasks_list(): return jsonify(tasks=store.q('SELECT * FROM tasks WHERE user_id=? ORDER BY arrival, task_id', (g.user['user_id'],)))
@app.post('/api/tasks')
@auth
def tasks_add():
    n, *rest = _task(request.get_json(force=True)); uid = g.user['user_id']
    cnt = store.q('SELECT COUNT(*) c FROM tasks WHERE user_id=?', (uid,), one=True)['c']
    i = store.ex('INSERT INTO tasks(user_id,name,arrival,length,deadline,memory_gb,ttype) VALUES(?,?,?,?,?,?,?)', (uid, n or f'Task-{cnt + 1}', *rest)); return jsonify(id=i)
@app.put('/api/tasks/<int:i>')
@auth
def tasks_edit(i):
    n, *rest = _task(request.get_json(force=True))
    store.ex('UPDATE tasks SET name=?,arrival=?,length=?,deadline=?,memory_gb=?,ttype=? WHERE task_id=? AND user_id=?', (n or f'Task-{i}', *rest, i, g.user['user_id'])); return jsonify(ok=True)
@app.delete('/api/tasks/<int:i>')
@auth
def tasks_del(i): store.ex('DELETE FROM tasks WHERE task_id=? AND user_id=?', (i, g.user['user_id'])); return jsonify(ok=True)
@app.delete('/api/tasks')
@auth
def tasks_clear(): store.ex('DELETE FROM tasks WHERE user_id=?', (g.user['user_id'],)); return jsonify(ok=True)
@app.post('/api/tasks/upload')
@auth
def tasks_upload():
    """Body {csv: text}. Needs columns arrival, length, deadline (names like arrival_s, length_MI, deadline_s accepted); optional name/task_id, memory, type."""
    text = (request.get_json(force=True).get('csv') or '').lstrip('\ufeff')
    rd = csv.DictReader(io.StringIO(text))
    if not rd.fieldnames: raise ValueError('The CSV file is empty.')
    cols = {c.strip().lower(): c for c in rd.fieldnames}
    pick = lambda *ks: next((cols[k] for k in ks if k in cols), None)
    ca, cl, cd = pick('arrival', 'arrival_s', 'arrival_time'), pick('length', 'length_mi', 'length_mi'), pick('deadline', 'deadline_s')
    if not (ca and cl and cd): raise ValueError('CSV needs columns: arrival (or arrival_s), length (or length_MI), deadline (or deadline_s). Found: ' + ', '.join(rd.fieldnames))
    cn, cm, ct = pick('name', 'task_id', 'id'), pick('memory', 'memory_gb', 'mem'), pick('type', 'ttype')
    rows, errs = [], []
    for ln, r in enumerate(rd, start=2):
        try:
            rows.append(_task(dict(name=(r.get(cn) or '') if cn else '', arrival=r[ca], length=r[cl], deadline=r[cd], memory_gb=(r.get(cm) or 0) if cm else 0, ttype=(r.get(ct) or 1) if ct else 1)))
        except (ValueError, TypeError, KeyError) as e: errs.append(f'row {ln}: {e}')
    if errs: raise ValueError(f'{len(errs)} invalid row(s), nothing imported. First problems: ' + ' | '.join(errs[:4]))
    if not rows: raise ValueError('No data rows found in the CSV.')
    uid = g.user['user_id']; base = store.q('SELECT COUNT(*) c FROM tasks WHERE user_id=?', (uid,), one=True)['c']
    with store.LOCK:
        store.db.executemany('INSERT INTO tasks(user_id,name,arrival,length,deadline,memory_gb,ttype) VALUES(?,?,?,?,?,?,?)',
                             [(uid, (n or f'Task-{base + k + 1}') if not n.isdigit() else f'Task-{n}', a, l, d, m, t) for k, (n, a, l, d, m, t) in enumerate(rows)]); store.db.commit()
    return jsonify(imported=len(rows))
@app.post('/api/tasks/generate')
@auth
def tasks_generate():
    """Uses the project's own generate_workload() (Poisson/bursty arrivals, I/O + CPU tasks)."""
    d = request.get_json(force=True); n = int(_num(d, 'n', 0, 'Number of tasks')); load = _num(d, 'load', 0, 'Load'); seed = int(d.get('seed') or 0)
    if n > 5000: raise ValueError('Maximum 5000 tasks per generation.')
    w = generate_workload(n, load, seed); uid = g.user['user_id']
    with store.LOCK:
        store.db.executemany('INSERT INTO tasks(user_id,name,arrival,length,deadline,memory_gb,ttype) VALUES(?,?,?,?,?,?,?)',
                             [(uid, f'Gen-{k + 1}', round(float(r[0]), 3), round(float(r[1]), 2), round(float(r[2]), 3), 0, float(r[3])) for k, r in enumerate(w)]); store.db.commit()
    return jsonify(generated=n)

# ---- run scheduling (background job with progress + stop) ----
@app.post('/api/run')
@auth
def run_start():
    d = request.get_json(force=True); uid = g.user['user_id']
    tids, vids, algos = d.get('task_ids'), d.get('vm_ids'), d.get('algorithms') or []
    tasks = store.q('SELECT task_id id, name, arrival, length, deadline, ttype FROM tasks WHERE user_id=?', (uid,))
    if tids: tasks = [t for t in tasks if t['id'] in set(tids)]
    vms = store.q('SELECT vm_id id, name, mips, power_w FROM vms WHERE user_id=? AND active=1 ORDER BY vm_id', (uid,))
    if vids: vms = [v for v in vms if v['id'] in set(vids)]
    engine.validate(tasks, vms, algos)                      # raises a friendly ValueError immediately
    jid = uuid.uuid4().hex[:10]; job = dict(id=jid, user=uid, status='running', progress=0.0, stop=False, error=None, batch=None, current=algos[0], t0=time.time())
    JOBS[jid] = job
    def work():
        try:
            def prog(f): job['progress'] = f; job['current'] = algos[min(int(f * len(algos)), len(algos) - 1)]
            res = engine.run(tasks, vms, algos, progress=prog, cancel=lambda: job['stop'])
            job['batch'], _ = store.save_batch(uid, res, len(tasks), len(vms)); job['status'] = 'done'; job['progress'] = 1.0
        except engine.Cancelled: job['status'] = 'stopped'
        except Exception as e:
            import traceback; traceback.print_exc(); job['status'] = 'error'; job['error'] = str(e)
    threading.Thread(target=work, daemon=True).start(); return jsonify(job_id=jid)
@app.get('/api/jobs/<jid>')
@auth
def job_get(jid):
    j = JOBS.get(jid)
    if not j or j['user'] != g.user['user_id']: return jsonify(error='Unknown job.'), 404
    return jsonify({k: j[k] for k in ('status', 'progress', 'error', 'batch', 'current')} | dict(elapsed=round(time.time() - j['t0'], 1)))
@app.post('/api/jobs/<jid>/stop')
@auth
def job_stop(jid):
    j = JOBS.get(jid)
    if j and j['user'] == g.user['user_id']: j['stop'] = True
    return jsonify(ok=True)

# ---- results ----
RUN_COLS = 'run_id,batch_id,created,algorithm,n_tasks,n_vms,makespan_s,makespan_ms,energy_kwh,utilization,sla_viol,throughput,wait_s,avg_exec_s,runtime_ms,notes'
@app.get('/api/batches')
@auth
def batches():
    rows = store.q(f'SELECT {RUN_COLS} FROM runs WHERE user_id=? ORDER BY run_id DESC', (g.user['user_id'],)); out = {}
    for r in rows: out.setdefault(r['batch_id'], dict(batch_id=r['batch_id'], created=r['created'], n_tasks=r['n_tasks'], n_vms=r['n_vms'], runs=[]))['runs'].append(r)
    return jsonify(batches=list(out.values()))
@app.get('/api/batches/<b>')
@auth
def batch_get(b):
    runs = store.q(f'SELECT {RUN_COLS} FROM runs WHERE user_id=? AND batch_id=? ORDER BY run_id', (g.user['user_id'], b))
    if not runs: return jsonify(error='Run not found.'), 404
    return jsonify(runs=runs)
@app.delete('/api/batches/<b>')
@auth
def batch_del(b): store.ex('DELETE FROM runs WHERE user_id=? AND batch_id=?', (g.user['user_id'], b)); return jsonify(ok=True)
@app.get('/api/runs/<int:rid>')
@auth
def run_get(rid):
    r = store.q(f'SELECT {RUN_COLS} FROM runs WHERE run_id=? AND user_id=?', (rid, g.user['user_id']), one=True)
    if not r: return jsonify(error='Run not found.'), 404
    al = store.q('SELECT task_id,task,vm_id,vm,start,finish,wait,exec,energy_j,violated,deadline FROM allocations WHERE run_id=? ORDER BY start', (rid,))
    vm = store.q('SELECT vm, COUNT(*) tasks, SUM(exec) busy FROM allocations WHERE run_id=? GROUP BY vm ORDER BY vm', (rid,))
    for v in vm: v['util'] = 100 * v['busy'] / r['makespan_s'] if r['makespan_s'] else 0
    return jsonify(run=r, allocation=al, vm_usage=vm)

@app.get('/api/dashboard')
@auth
def dashboard():
    uid = g.user['user_id']; one = lambda s, a=(): store.q(s, a, one=True)
    nt = one('SELECT COUNT(*) c FROM tasks WHERE user_id=?', (uid,))['c']; nv = one('SELECT COUNT(*) c, SUM(active) a FROM vms WHERE user_id=?', (uid,))
    last = one('SELECT * FROM runs WHERE user_id=? ORDER BY run_id DESC LIMIT 1', (uid,)); out = dict(tasks=nt, vms=nv['c'], active_vms=nv['a'] or 0, runs=one('SELECT COUNT(*) c FROM runs WHERE user_id=?', (uid,))['c'], last=last)
    if last:
        out['scheduled'] = last['n_tasks']; out['pending'] = max(0, nt - last['n_tasks'])
        out['violated'] = one('SELECT SUM(violated) s FROM allocations WHERE run_id=?', (last['run_id'],))['s'] or 0
    recent = store.q('SELECT run_id,batch_id,created,algorithm,makespan_s,sla_viol,energy_kwh FROM runs WHERE user_id=? ORDER BY run_id DESC LIMIT 8', (uid,))
    return jsonify(out | dict(recent=recent))

@app.post('/api/export')
@auth
def export():
    """Writes a CSV into Documents/CloudFlow_exports and returns the path (works reliably inside the desktop window)."""
    d = request.get_json(force=True); uid = g.user['user_id']
    folder = os.path.join(os.path.expanduser('~'), 'Documents', 'CloudFlow_exports'); os.makedirs(folder, exist_ok=True)
    if d.get('run_id'):
        r = store.q('SELECT run_id,algorithm,batch_id FROM runs WHERE run_id=? AND user_id=?', (d['run_id'], uid), one=True)
        if not r: raise ValueError('Run not found.')
        rows = store.q('SELECT task_id,task,vm_id,vm,start,finish,wait,exec,energy_j,violated,deadline FROM allocations WHERE run_id=? ORDER BY start', (r['run_id'],))
        path = os.path.join(folder, f"allocation_{r['algorithm'].replace(' ', '_').replace('(', '').replace(')', '')}_{r['batch_id']}.csv")
    else:
        rows = store.q(f'SELECT {RUN_COLS} FROM runs WHERE user_id=? AND batch_id=? ORDER BY run_id', (uid, d.get('batch_id')))
        if not rows: raise ValueError('Nothing to export.')
        path = os.path.join(folder, f"comparison_{d['batch_id']}.csv")
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    return jsonify(path=path, rows=len(rows))

def run_server(port):
    app.run(host='127.0.0.1', port=port, threaded=True, use_reloader=False)
