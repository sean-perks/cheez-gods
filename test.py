import numpy as np
import pprint

def wm(m1, c1, m2, c2):
    wm = ((m1 * c1) + (m2 * c2) / (c1 + c2))
    return wm


all = np.array([1, 2, 3, 6, 3, 4, 2, 8, 102, 32, 4, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 1, 2, 3, 6, 7, 8, 9, 8, 102, 32, 4, 6, 6, 6, 12, 12, 12, 66, 5, 3, 4, 5, 6, 8])

a = np.array([1, 2, 3, 6, 3, 4, 2])
b = np.array([8, 102, 32])
c = np.array([4, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6])
d = np.array([1, 2, 3, 6, 7, 8, 9])
e = np.array([8, 102, 32])
f = np.array([4, 6, 6, 6, 12, 12, 12, 66, 5, 3, 4, 5, 6, 8])

nl = [a, b, c, d, e, f]

d = {}
c = 0
for ar in nl:
    if c in d.keys():
        d[c]["mean"] = wm(np.mean(ar), len(ar), d[c]["mean"], d[c]["count"])
        d[c]["count"] += d[c]["count"]
    else:
        d[c] = {"mean": np.mean(ar), "count": len(ar)}


print(f"All mean: {np.mean(all)}")
print(f"All mean: {len(all)}")

pprint.pp(d)