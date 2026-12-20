"""Deep Q-Network in pure NumPy: 2 hidden layers, experience replay, target network, eps-greedy, Adam.
Options (all off by default = original behaviour): double DQN, no target network, tiny replay, MCT-demonstration warm start (large-margin loss)."""
import numpy as np

class QNet:
    def __init__(self, sd, na, h=128, seed=0):
        r = np.random.default_rng(seed)
        self.p = {'W1': r.normal(0, np.sqrt(2/sd), (sd, h)), 'b1': np.zeros(h),
                  'W2': r.normal(0, np.sqrt(2/h), (h, h)),   'b2': np.zeros(h),
                  'W3': r.normal(0, np.sqrt(2/h), (h, na)),  'b3': np.zeros(na)}
        self.p = {k: v.astype(np.float32) for k, v in self.p.items()}
        self.m = {k: np.zeros_like(v) for k, v in self.p.items()}
        self.v = {k: np.zeros_like(v) for k, v in self.p.items()}; self.t = 0
    def forward(self, x, cache=False):
        p = self.p; z1 = x @ p['W1'] + p['b1']; h1 = np.maximum(z1, 0)
        z2 = h1 @ p['W2'] + p['b2']; h2 = np.maximum(z2, 0); q = h2 @ p['W3'] + p['b3']
        return (q, (x, z1, h1, z2, h2)) if cache else q
    def train_batch(self, s, a, y, lr=1e-3, exp=None, margin=0.8, lam=1.0):
        """TD (Huber-style) update. If `exp` (bool mask of demonstration rows) is given, add the DQfD large-margin loss on those rows."""
        q, (x, z1, h1, z2, h2) = self.forward(s, True); B = len(s); ar = np.arange(B)
        td = q[ar, a] - y
        dq = np.zeros_like(q); dq[ar, a] = np.clip(td, -1, 1) / B
        if exp is not None and exp.any():
            aug = q + margin * (1 - np.eye(q.shape[1], dtype=q.dtype)[a]); ast = aug.argmax(1); ix = ar[exp]
            dq[ix, ast[ix]] += lam / B; dq[ix, a[ix]] -= lam / B
        g = {}
        g['W3'] = h2.T @ dq; g['b3'] = dq.sum(0)
        d2 = (dq @ self.p['W3'].T) * (z2 > 0); g['W2'] = h1.T @ d2; g['b2'] = d2.sum(0)
        d1 = (d2 @ self.p['W2'].T) * (z1 > 0); g['W1'] = x.T @ d1;  g['b1'] = d1.sum(0)
        self.t += 1; b1, b2 = 0.9, 0.999
        for k in self.p:
            self.m[k] = b1*self.m[k] + (1-b1)*g[k]; self.v[k] = b2*self.v[k] + (1-b2)*g[k]**2
            mh = self.m[k]/(1-b1**self.t); vh = self.v[k]/(1-b2**self.t)
            self.p[k] -= (lr * mh / (np.sqrt(vh) + 1e-8)).astype(np.float32)
        return float(np.mean(td**2))
    def copy_from(self, o): self.p = {k: v.copy() for k, v in o.p.items()}

class Replay:
    def __init__(self, cap, sd):
        self.s = np.zeros((cap, sd), np.float32); self.s2 = np.zeros((cap, sd), np.float32)
        self.a = np.zeros(cap, np.int64); self.r = np.zeros(cap, np.float32); self.d = np.zeros(cap, np.float32)
        self.cap, self.n, self.i = cap, 0, 0
    def push(self, s, a, r, s2, d):
        i = self.i; self.s[i], self.a[i], self.r[i], self.s2[i], self.d[i] = s, a, r, s2, d
        self.i = (i + 1) % self.cap; self.n = min(self.n + 1, self.cap)
    def sample(self, B, rng):
        k = rng.integers(0, self.n, B); return self.s[k], self.a[k], self.r[k], self.s2[k], self.d[k]

class DQNAgent:
    def __init__(self, sd, na, gamma=0.95, lr=1e-3, buf=10000, batch=64, target_every=300, seed=0,
                 double=False, use_target=True, min_buf=500, demo=None, demo_batch=16):
        self.q = QNet(sd, na, seed=seed); self.tq = QNet(sd, na, seed=seed); self.tq.copy_from(self.q)
        self.buf = Replay(buf, sd); self.rng = np.random.default_rng(seed)
        self.gamma, self.lr, self.batch, self.target_every, self.na, self.steps = gamma, lr, batch, target_every, na, 0
        self.double, self.use_target, self.min_buf, self.demo, self.demo_batch = double, use_target, min_buf, demo, demo_batch
    def act(self, s, eps):
        if self.rng.random() < eps: return int(self.rng.integers(self.na))
        return int(np.argmax(self.q.forward(s[None])[0]))
    def _targets(self, s2, r, d):
        tq = self.tq if self.use_target else self.q
        if self.double: nxt = tq.forward(s2)[np.arange(len(s2)), self.q.forward(s2).argmax(1)]   # Double DQN
        else: nxt = tq.forward(s2).max(1)
        return r + (1 - d) * self.gamma * nxt                                                    # Bellman target
    def learn(self):
        self.steps += 1
        if self.buf.n < self.min_buf: return None
        k = self.demo_batch if self.demo is not None else 0
        s, a, r, s2, d = self.buf.sample(self.batch - k, self.rng); exp = None
        if k:
            ds = self.demo.sample(k, self.rng); s, a, r, s2, d = [np.concatenate([x, y]) for x, y in zip((s, a, r, s2, d), ds)]
            exp = np.r_[np.zeros(self.batch - k, bool), np.ones(k, bool)]
        loss = self.q.train_batch(s, a, self._targets(s2, r, d), self.lr, exp)
        if self.use_target and self.steps % self.target_every == 0: self.tq.copy_from(self.q)   # theta- <- theta
        return loss
    def pretrain(self, steps):
        """Offline phase on demonstration transitions only: TD loss + large-margin loss."""
        ones = np.ones(self.batch, bool)
        for t in range(steps):
            s, a, r, s2, d = self.demo.sample(self.batch, self.rng)
            self.q.train_batch(s, a, self._targets(s2, r, d), self.lr, ones)
            if (t + 1) % self.target_every == 0: self.tq.copy_from(self.q)
        self.tq.copy_from(self.q)
