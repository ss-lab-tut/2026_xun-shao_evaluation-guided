"""Run the margin grid and record PER-SEED rows to CSV (for figures/tables).
Usage: python3 margin_grid.py <p> <m1> <m2> ...
Appends rows: p, m, seed, W_learn, p_needed, delta, DG_a0, DG_a1, DG_max, W_exact_p, W_exact_pm
"""
import sys, os, csv, numpy as np, time
import three_tier as tt
from safety_margin import learned_selector_margin
from min_enforcement import min_enforcement, disc_welfare

CSV = "/home/claude/margin_grid.csv"

def main():
    p = float(sys.argv[1]); margins = [float(x) for x in sys.argv[2:]]
    new = not os.path.exists(CSV)
    f = open(CSV, "a", newline=""); w = csv.writer(f)
    if new:
        w.writerow(["p","m","seed","W_learn","p_needed","delta","DG_a0","DG_a1","DG_max",
                    "W_exact_p","W_exact_pm"])
    t0 = time.time()
    W_ex_p = disc_welfare(tt.tb, tt.exact_selector(p))
    for mg in margins:
        W_ex_pm = disc_welfare(tt.tb, tt.exact_selector(max(0.0, p-mg)))
        for seed in tt.SEEDS:
            mu = learned_selector_margin(p, mg, seed)
            wl = disc_welfare(tt.tb, mu)
            pn, _ = min_enforcement(tt.tb, mu)
            d0 = tt.learned_audit(mu, p, 0, seed)
            d1 = tt.learned_audit(mu, p, 1, seed)
            w.writerow([p, mg, seed, f"{wl:.4f}", f"{pn:.5f}", f"{pn-p:.5f}",
                        f"{d0:.4f}", f"{d1:.4f}", f"{max(d0,d1):.4f}",
                        f"{W_ex_p:.4f}", f"{W_ex_pm:.4f}"])
        f.flush()
        print(f"p={p} m={mg} done ({time.time()-t0:.0f}s)", flush=True)
    f.close()

if __name__ == "__main__":
    main()
