"""SQLite persistence: users, sessions, VMs, tasks, runs (experiment history) and per-task allocations."""
import os, sqlite3, hashlib, secrets, json, threading, time

def data_dir():
    base = os.environ.get('CLOUDFLOW_HOME') or os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~'), 'CloudFlow')
    os.makedirs(base, exist_ok=True); return base

DB_PATH = os.path.join(data_dir(), 'cloudflow.db')
LOCK = threading.RLock()
SCHEMA = '''
CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, salt BLOB, pw BLOB, created TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, expires REAL);
CREATE TABLE IF NOT EXISTS vms(vm_id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, mips REAL, memory_gb REAL, bandwidth_mbps REAL, power_w REAL, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS tasks(task_id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, arrival REAL, length REAL, deadline REAL, memory_gb REAL DEFAULT 0, ttype REAL DEFAULT 1);
CREATE TABLE IF NOT EXISTS runs(run_id INTEGER PRIMARY KEY, batch_id TEXT, user_id INTEGER, created TEXT, algorithm TEXT, n_tasks INTEGER, n_vms INTEGER,
  makespan_s REAL, makespan_ms REAL, energy_kwh REAL, utilization REAL, sla_viol REAL, throughput REAL, wait_s REAL, avg_exec_s REAL, runtime_ms REAL, notes TEXT);
CREATE TABLE IF NOT EXISTS allocations(alloc_id INTEGER PRIMARY KEY, run_id INTEGER REFERENCES runs ON DELETE CASCADE, task_id INTEGER, task TEXT, vm_id INTEGER, vm TEXT,
  start REAL, finish REAL, wait REAL, exec REAL, energy_j REAL, violated INTEGER, deadline REAL);
CREATE INDEX IF NOT EXISTS ix_alloc ON allocations(run_id);
'''
db = sqlite3.connect(DB_PATH, check_same_thread=False); db.row_factory = sqlite3.Row
db.execute('PRAGMA foreign_keys=ON'); db.executescript(SCHEMA); db.commit()

def q(sql, args=(), one=False):
    with LOCK:
        cur = db.execute(sql, args); rows = [dict(r) for r in cur.fetchall()]; db.commit()
        return (rows[0] if rows else None) if one else rows
def ex(sql, args=()):
    with LOCK:
        cur = db.execute(sql, args); db.commit(); return cur.lastrowid

def _hash(pw, salt): return hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)

# Starting VM list = the 8-VM fleet from the project's env.py (MIPS, power); memory/bandwidth are editable config values
# (the original scheduling model uses MIPS and power only - see README).
DEFAULT_VMS = [('VM-1',500,4,50,50),('VM-2',500,4,50,50),('VM-3',1000,8,100,90),('VM-4',1000,8,100,90),
               ('VM-5',1500,16,200,140),('VM-6',1500,16,200,140),('VM-7',2000,32,400,220),('VM-8',2000,32,400,220)]

def register(name, pw):
    name = (name or '').strip()
    if len(name) < 3: raise ValueError('Username must be at least 3 characters.')
    if len(pw or '') < 6: raise ValueError('Password must be at least 6 characters.')
    if q('SELECT 1 FROM users WHERE name=? COLLATE NOCASE', (name,), one=True): raise ValueError('That username is already taken.')
    salt = secrets.token_bytes(16)
    uid = ex('INSERT INTO users(name,salt,pw,created) VALUES(?,?,?,datetime("now","localtime"))', (name, salt, _hash(pw, salt)))
    for n, mips, mem, bw, pw_ in DEFAULT_VMS:
        ex('INSERT INTO vms(user_id,name,mips,memory_gb,bandwidth_mbps,power_w) VALUES(?,?,?,?,?,?)', (uid, n, mips, mem, bw, pw_))
    return uid

def login(name, pw):
    u = q('SELECT * FROM users WHERE name=? COLLATE NOCASE', ((name or '').strip(),), one=True)
    if not u or not secrets.compare_digest(_hash(pw or '', u['salt']), u['pw']): raise ValueError('Invalid username or password.')
    tok = secrets.token_urlsafe(32); ex('INSERT INTO sessions VALUES(?,?,?)', (tok, u['user_id'], time.time() + 12 * 3600))
    return tok, dict(user_id=u['user_id'], name=u['name'])

def user_for(token):
    s = q('SELECT s.user_id, u.name, s.expires FROM sessions s JOIN users u USING(user_id) WHERE token=?', (token,), one=True)
    if not s or s['expires'] < time.time(): return None
    return dict(user_id=s['user_id'], name=s['name'])

def logout(token): ex('DELETE FROM sessions WHERE token=?', (token,))

def save_batch(uid, results, n_tasks, n_vms):
    batch = time.strftime('%Y%m%d-%H%M%S') + '-' + secrets.token_hex(2); ids = []
    for r in results:
        m = r['metrics']
        rid = ex('INSERT INTO runs(batch_id,user_id,created,algorithm,n_tasks,n_vms,makespan_s,makespan_ms,energy_kwh,utilization,sla_viol,throughput,wait_s,avg_exec_s,runtime_ms,notes)'
                 ' VALUES(?,?,datetime("now","localtime"),?,?,?,?,?,?,?,?,?,?,?,?,?)',
                 (batch, uid, r['algorithm'], n_tasks, n_vms, m['makespan_s'], m['makespan_ms'], m['energy_kwh'], m['utilization'], m['sla_viol'],
                  m['throughput'], m['wait_s'], m['avg_exec_s'], r['runtime_ms'], '; '.join(r.get('notes') or [])))
        with LOCK:
            db.executemany('INSERT INTO allocations(run_id,task_id,task,vm_id,vm,start,finish,wait,exec,energy_j,violated,deadline) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                           [(rid, a['task_id'], a['task'], a['vm_id'], a['vm'], a['start'], a['finish'], a['wait'], a['exec'], a['energy_j'], a['violated'], a['deadline']) for a in r['allocation']])
            db.commit()
        ids.append(rid)
    return batch, ids
