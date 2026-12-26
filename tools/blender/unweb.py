# After bake.py: drop triangles tied to both shins, which stretch into a web when the legs part. usage: unweb.py model.bin
import sys, struct, numpy as np
dt = np.dtype([('p', '<f4', 3), ('n', 'i1', 4), ('uv', '<u2', 2), ('m', 'u1'), ('part', 'u1'), ('pad', 'u1', 2), ('b', 'u1', 4), ('w', 'u1', 4)])
d = open(sys.argv[1], 'rb').read(); o = 384; out = d[:o]
for l in range(2):
    nv, ni = struct.unpack_from('<2I', d, o); o += 8; raw = d[o:o + nv * dt.itemsize]; v = np.frombuffer(raw, dt); o += len(raw); t = np.frombuffer(d, '<u4', ni, o).reshape(-1, 3); o += ni * 4
    leg = lambda a: (np.isin(v['b'], a) * v['w'].astype(int)).sum(1)
    bad = (leg([11, 12])[t] > 40).any(1) & (leg([14, 15])[t] > 40).any(1); t = t[~bad]; print('level', l, 'dropped', bad.sum()); out += struct.pack('<2I', nv, t.size) + raw + t.tobytes()
open(sys.argv[1], 'wb').write(out + d[o:])
