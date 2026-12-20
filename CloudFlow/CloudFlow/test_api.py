"""API smoke test: python test_api.py   (uses a temporary database via CLOUDFLOW_HOME)"""
import os, tempfile, time
os.environ.setdefault('CLOUDFLOW_HOME', tempfile.mkdtemp())
import server
c = server.app.test_client(); H = {}
def call(m, url, **kw):
    r = getattr(c, m)(url, headers=H, **kw); return r.status_code, r.get_json()
ok = lambda cond, msg: print(('PASS ' if cond else 'FAIL ') + msg) or (cond or exit(1))
s, j = call('post', '/api/register', json=dict(username='ab', password='123456')); ok(s == 400, 'short username rejected: ' + j['error'])
s, j = call('post', '/api/register', json=dict(username='faculty', password='secret1')); ok(s == 200 and j['token'], 'register + auto login'); H['Authorization'] = 'Bearer ' + j['token']
s, j = call('post', '/api/register', json=dict(username='Faculty', password='secret1')); ok(s == 400, 'duplicate user rejected (case-insens.)')
s, j = call('post', '/api/login', json=dict(username='faculty', password='wrong!!')); ok(s == 400, 'bad password rejected')
s, j = call('post', '/api/login', json=dict(username='faculty', password='secret1')); ok(s == 200, 'login ok')
s, j = call('get', '/api/vms'); ok(len(j['vms']) == 8, '8 default VMs')
s, j = call('post', '/api/vms', json=dict(name='X', mips=-5, memory_gb=4, bandwidth_mbps=10, power_w=50)); ok(s == 400, 'VM validation: ' + j['error'])
s, j = call('post', '/api/tasks', json=dict(name='bad', arrival=5, length=1000, deadline=3)); ok(s == 400, 'task validation: ' + j['error'])
s, j = call('post', '/api/tasks', json=dict(name='manual', arrival=1, length=2000, deadline=20, memory_gb=2, ttype=1)); ok(s == 200, 'add task')
csvtext = open('sample_data/full_input_tasks.csv').read()
s, j = call('post', '/api/tasks/upload', json=dict(csv=csvtext)); ok(s == 200 and j['imported'] == 500, f"CSV upload {j}")
s, j = call('post', '/api/tasks/upload', json=dict(csv='a,b\n1,2')); ok(s == 400, 'bad CSV rejected: ' + j['error'][:60])
s, j = call('get', '/api/tasks'); ok(len(j['tasks']) == 501, '501 tasks stored')
s, j = call('post', '/api/run', json=dict(algorithms=['DRL (DQN)'], vm_ids=[v['vm_id'] for v in call('get', '/api/vms')[1]['vms']][:3])); ok(s == 400, 'DQN on 3 VMs blocked: ' + j['error'][:50])
algos = ['FCFS', 'Min-Min', 'GA', 'PSO', 'DRL (DQN)', 'Hybrid DRL-GA-PSO']
s, j = call('post', '/api/run', json=dict(algorithms=algos)); ok(s == 200, 'run started'); jid = j['job_id']
for _ in range(120):
    s, st = call('get', f'/api/jobs/{jid}')
    if st['status'] != 'running': break
    time.sleep(0.5)
ok(st['status'] == 'done', f"job done {st}"); b = st['batch']
s, j = call('get', f'/api/batches/{b}'); ok(len(j['runs']) == 6, '6 runs saved'); rid = j['runs'][-1]['run_id']
for r in j['runs']: print('    ', r['algorithm'], round(r['makespan_s'], 1), round(r['sla_viol'], 2), round(r['energy_kwh'], 4), round(r['utilization'], 1))
s, j = call('get', f'/api/runs/{rid}'); ok(len(j['allocation']) == 501 and len(j['vm_usage']) == 8, 'allocation table + per-VM usage')
s, j = call('get', '/api/dashboard'); ok(j['tasks'] == 501 and j['last']['n_tasks'] == 501, f"dashboard {j['tasks']} tasks, pending {j['pending']}")
s, j = call('post', '/api/export', json=dict(batch_id=b)); ok(s == 200 and os.path.exists(j['path']), 'comparison CSV exported -> ' + j['path'])
s, j = call('post', '/api/export', json=dict(run_id=rid)); ok(s == 200 and j['rows'] == 501, 'allocation CSV exported')
# stop test
s, j = call('post', '/api/run', json=dict(algorithms=['Hybrid DRL-GA-PSO'] * 3)); jid = j['job_id']; call('post', f'/api/jobs/{jid}/stop'); time.sleep(1.5)
ok(call('get', f'/api/jobs/{jid}')[1]['status'] in ('stopped', 'done'), 'stop request handled')
s, j = call('get', '/api/vms'); ok(j['vms'][0]['tasks'] > 0, 'per-VM allocation visible on VM page')
call('post', '/api/logout'); s, j = call('get', '/api/me'); ok(s == 401, 'session invalid after logout')
print('ALL API TESTS PASSED')
