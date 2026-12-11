"""Small math / animation helpers (pure python + mathutils)."""
import math
from mathutils import Vector


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp(t)
    return t * t * t * (t * (6 * t - 15) + 10)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t ** 3


def back_out(t, s=1.70158):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def pulse(t, a, b, fade=0.12):
    """0..1..0 window between a and b with soft edges."""
    return smooth((t - a) / fade) * (1 - smooth((t - b) / fade))


def _mix(a, b, f):
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, f) for x, y in zip(a, b))
    if isinstance(a, Vector):
        return a.lerp(b, f)
    return lerp(a, b, f)


def K(t, keys, ease=smooth):
    """Keyframe lookup. keys=[(time, value), ...] sorted by time; eased between keys.
    Values can be float / tuple / Vector."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return _mix(v0, v1, ease((t - t0) / max(t1 - t0, 1e-6)))
    return keys[-1][1]


def S(t, states):
    """Piecewise-constant lookup: states=[(time, value), ...]."""
    cur = states[0][1]
    for ts, v in states:
        if t >= ts:
            cur = v
    return cur


def wob(t, f=1.0, seed=0.0):
    """Smooth pseudo-noise in [-1, 1]."""
    return (math.sin(t * f * 6.2831 + seed) * 0.55 + math.sin(t * f * 2.17 * 6.2831 + seed * 1.7) * 0.3
            + math.sin(t * f * 4.63 * 6.2831 + seed * 0.6) * 0.15)


def ik2(S_, T, L1, L2, pole):
    """Two-bone IK: returns (elbow, hand). pole = direction the joint bends toward."""
    S_, T, pole = Vector(S_), Vector(T), Vector(pole)
    d = T - S_
    dist = d.length
    reach = (L1 + L2) * 0.999
    if dist > reach:
        T = S_ + d.normalized() * reach
        d = T - S_
        dist = reach
    dist = max(dist, abs(L1 - L2) + 1e-3)
    n = d.normalized()
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(L1 * L1 - a * a, 0.0))
    perp = pole - n * pole.dot(n)
    if perp.length < 1e-4:
        perp = Vector((0, 0, 1)) - n * n.z
    perp.normalize()
    return S_ + n * a + perp * h, T


def pchip(t, keys):
    """Monotone cubic through (time, value) keys -> smooth camera paths with no overshoot."""
    ts = [k[0] for k in keys]
    vs = [k[1] for k in keys]
    n = len(ts)
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    h = [ts[i + 1] - ts[i] for i in range(n - 1)]
    d = [(vs[i + 1] - vs[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    if n == 2:
        m = [d[0], d[0]]
    else:
        for i in range(1, n - 1):
            if d[i - 1] * d[i] > 0:
                w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        m[0] = d[0] if (d[0] * (2 * d[0] - d[1]) > 0 and abs(d[0]) < abs(d[1]) * 3) else 0.0
        m[0] = d[0]
        m[-1] = d[-1]
    i = max(j for j in range(n - 1) if ts[j] <= t)
    x = (t - ts[i]) / h[i]
    h00, h10, h01, h11 = 2 * x**3 - 3 * x**2 + 1, x**3 - 2 * x**2 + x, -2 * x**3 + 3 * x**2, x**3 - x**2
    return h00 * vs[i] + h10 * h[i] * m[i] + h01 * vs[i + 1] + h11 * h[i] * m[i + 1]


def path(t, keys):
    """keys=[(time, (v0, v1, ...)), ...] -> tuple, pchip per component."""
    n = len(keys[0][1])
    return tuple(pchip(t, [(k[0], k[1][i]) for k in keys]) for i in range(n))


def yaw_to(p, target):
    """Z-rotation that makes a character (front = -Y) face `target` from position `p`."""
    return math.atan2(target[0] - p[0], -(target[1] - p[1]))
