"""E2: two-level full factorial screening (experiment_protocol.md Sec. 3)."""
import pathlib
import sys
import time
from itertools import product

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402

SIZES = [(14, 10), (16, 11), (20, 14), (24, 17), (30, 21)]
rows = []
t0 = time.process_time()
for (N, k), d, dy, (pzn, pz) in product(SIZES, (0.03, 0.10), (0.025, 0.075),
                                        (("def", C.PZ_DEF), ("test", C.PZ_TEST))):
    m = C.metrics(C.make_env(N, k, d, dy, pz))
    m["pz_name"] = pzn
    rows.append(m)
    print(f"N={N} k={k} d={d} dy={dy} pz={pzn}  G_cap={100*m['G_cap']:+.3f}%  "
          f"G_inf={100*m['G_inf']:+.3f}%  rho={m['retention']:.3f}  cpu={m['cpu_s']:.0f}s", flush=True)
C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0), "e2_screening.json")
