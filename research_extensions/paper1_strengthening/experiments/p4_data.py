"""Phase 4, step 1: daily data set and assumption audit (reports/phase4_data_sources.md,
reports/phase4_assumption_audit.md). Reads the raw files of data_external/raw (fetch_data.sh) and
writes
  data_external/derived/daily_pv_yield.csv   household x day PV yield (kWh/kWp), quality flags
  data_external/derived/daily_price.csv      day: evening, midday, daily mean RRP (A$/MWh), demand
  results/p4_data_audit.json                 quality, calibrated parameters, assumption checks
Definitions (phase4_protocol.md Sec. 2):
  * day d = calendar date of the Ausgrid file (local time; EST/EDT). AEMO intervals are NEM time
    (AEST, no daylight saving); the evening window is taken in NEM time.
  * PV yield Y_id = sum of the 48 GG half-hours of day d / generator capacity (kWh/kWp).
  * evening price e_d = mean RRP of the trading intervals ending 16:30..20:00 (NEM time).
  * z_d = 1 if e_d >= tau_z; y_id = 1 if Y_id >= theta_y.
  * groups: households split at the median of their annual mean yield; L = upper half (higher p)."""
import csv
import datetime as dt
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
EXT = HERE.parent
RAW = EXT / "data_external" / "raw"
DER = EXT / "data_external" / "derived"
DER.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(EXT / "src"))
import common as C  # noqa: E402

AUSGRID_CSV = RAW / "2012-2013 Solar home electricity data v2.csv"
THETA_Y = dict(main=3.0, low=2.0, high=4.0)          # kWh/kWp per day
TAU_Z = dict(main=0.50, high=0.75)                   # quantile of the evening price
EXCL_MISSING_DAYS = 0.05
EXCL_YIELD = (1.0, 6.0)                              # plausible annual mean kWh/kWp/day
SEASONS = dict(winter=(7, 8, 9), spring=(10, 11, 12), summer=(1, 2, 3), autumn=(4, 5, 6))


def read_ausgrid():
    gg, cap, pc, quality = {}, {}, {}, {}
    with open(AUSGRID_CSV, newline="") as f:
        r = csv.reader(f)
        next(r)
        header = next(r)
        assert header[:5] == ["Customer", "Generator Capacity", "Postcode", "Consumption Category", "date"]
        for row in r:
            if row[3] != "GG":
                continue
            c = int(row[0])
            d = dt.datetime.strptime(row[4], "%d/%m/%Y").date()
            vals = row[5:53]
            miss = sum(v.strip() == "" for v in vals)
            x = np.array([float(v) if v.strip() != "" else np.nan for v in vals])
            gg[(c, d)] = x
            cap[c] = float(row[1])
            pc[c] = row[2]
            quality[(c, d)] = (miss, row[53] if len(row) > 53 else "")
    return gg, cap, pc, quality


def read_aemo():
    out = {}
    for p in sorted((RAW / "aemo").glob("PRICE_AND_DEMAND_*_NSW1.csv")):
        with open(p, newline="") as f:
            for row in csv.DictReader(f):
                t = dt.datetime.strptime(row["SETTLEMENTDATE"], "%Y/%m/%d %H:%M:%S")
                out[t] = (float(row["RRP"]), float(row["TOTALDEMAND"]))
    return out


def daily_price(aemo, days):
    rec, by = {}, {}
    for t, (p, q) in aemo.items():
        end = t - dt.timedelta(minutes=1)          # interval ending at 00:00 belongs to the previous day
        by.setdefault(end.date(), []).append((t, p, q))
    for d in days:
        xs = by.get(d, [])
        hour = lambda t: (t.hour + t.minute / 60) if t.hour + t.minute > 0 else 24.0
        ev = [p for t, p, q in xs if 16.0 < hour(t) <= 20.0]
        md = [p for t, p, q in xs if 10.0 < hour(t) <= 15.0]
        rec[d] = dict(evening=float(np.mean(ev)) if len(ev) == 8 else np.nan, n_evening=len(ev),
                      midday=float(np.mean(md)) if md else np.nan, daily=float(np.mean([p for _, p, _ in xs])) if xs else np.nan,
                      demand_evening=float(np.mean([q for t, p, q in xs if 16.0 < hour(t) <= 20.0])) if ev else np.nan,
                      n_intervals=len(xs))
    return rec


def markov(z):
    z = np.asarray(z, int)
    P = np.zeros((2, 2))
    for a, b in zip(z[:-1], z[1:]):
        P[a, b] += 1
    n = P.sum(1, keepdims=True)
    return (P / n).tolist(), n.ravel().tolist()


def second_order(z):
    z = np.asarray(z, int)
    out = {}
    for a in (0, 1):
        for b in (0, 1):
            m = (z[:-2] == a) & (z[1:-1] == b)
            out[f"{a}{b}"] = [float(z[2:][m].mean()) if m.any() else None, int(m.sum())]
    return out


def audit_y(Y, groups, z, theta):
    """Y: households x days yield; groups: 0/1 per household; z: days. Binary y = Y >= theta."""
    y = (Y >= theta).astype(float)
    valid = ~np.isnan(Y)
    y[~valid] = np.nan
    out = dict(theta_y=theta)
    for g, lab in ((0, "L"), (1, "H")):
        yy = y[groups == g]
        p = float(np.nanmean(yy))
        # temporal: P(y_t=1 | y_{t-1}=1), P(y_t=1 | y_{t-1}=0)
        a, b = yy[:, :-1], yy[:, 1:]
        m = ~np.isnan(a) & ~np.isnan(b)
        p11 = float(np.mean(b[m & (a == 1)]))
        p01 = float(np.mean(b[m & (a == 0)]))
        # cross-household: dispersion of the daily count vs binomial, mean pairwise correlation
        cnt = np.nansum(yy, 0)
        nobs = np.sum(~np.isnan(yy), 0)
        share = cnt / nobs
        disp = float(np.var(share) / (p * (1 - p) / np.mean(nobs)))
        cc = np.corrcoef(np.nan_to_num(yy, nan=p))
        iu = np.triu_indices(cc.shape[0], 1)
        pair = float(np.nanmean(cc[iu]))
        # price-PV: P(y=1 | z)
        pz1 = float(np.nanmean(yy[:, z == 1]))
        pz0 = float(np.nanmean(yy[:, z == 0]))
        corr_share_z = float(np.corrcoef(share, z)[0, 1])
        frac_all = dict(share_ge_0_9=float(np.mean(share >= 0.9)), share_le_0_1=float(np.mean(share <= 0.1)))
        out[lab] = dict(p=p, P_y1_given_prev1=p11, P_y1_given_prev0=p01, dispersion_index=disp,
                        mean_pairwise_corr=pair, P_y1_given_z1=pz1, P_y1_given_z0=pz0, corr_daily_share_z=corr_share_z,
                        n_households=int(yy.shape[0]), **frac_all)
    return out


def main():
    gg, cap, pc, quality = read_ausgrid()
    custs = sorted(cap)
    days = sorted({d for (_, d) in gg})
    D = len(days)
    Y = np.full((len(custs), D), np.nan)
    neg, nanhh = 0, 0
    for i, c in enumerate(custs):
        for j, d in enumerate(days):
            x = gg.get((c, d))
            if x is None:
                continue
            if np.isnan(x).any():
                nanhh += 1
                continue
            neg += int((x < 0).sum())
            Y[i, j] = x.sum() / cap[c]
    miss = np.isnan(Y).mean(1)
    mean_y = np.nanmean(Y, 1)
    keep = (miss <= EXCL_MISSING_DAYS) & (mean_y >= EXCL_YIELD[0]) & (mean_y <= EXCL_YIELD[1]) & np.array([cap[c] > 0 for c in custs])
    excluded = [dict(customer=c, missing=float(miss[i]), mean_yield=float(mean_y[i]), capacity=cap[c])
                for i, c in enumerate(custs) if not keep[i]]
    Yk = Y[keep]
    ck = [c for i, c in enumerate(custs) if keep[i]]
    med = np.median(mean_y[keep])
    groups = np.where(mean_y[keep] >= med, 0, 1)          # 0 = L (higher yield), 1 = H
    aemo = read_aemo()
    pr = daily_price(aemo, days)
    ev = np.array([pr[d]["evening"] for d in days])
    price_missing = int(np.isnan(ev).sum())
    # derived files
    with open(DER / "daily_pv_yield.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer", "capacity_kWp", "postcode", "group", "included"] + [d.isoformat() for d in days])
        gi = {c: g for c, g in zip(ck, groups)}
        for i, c in enumerate(custs):
            w.writerow([c, cap[c], pc[c], {0: "L", 1: "H"}.get(gi.get(c), ""), int(keep[i])] +
                       ["" if np.isnan(v) else f"{v:.4f}" for v in Y[i]])
    with open(DER / "daily_price.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "evening_rrp", "midday_rrp", "daily_rrp", "evening_demand", "n_intervals"])
        for d in days:
            r = pr[d]
            w.writerow([d.isoformat(), f"{r['evening']:.4f}", f"{r['midday']:.4f}", f"{r['daily']:.4f}",
                        f"{r['demand_evening']:.2f}", r["n_intervals"]])
    out = dict(period=[days[0].isoformat(), days[-1].isoformat()], n_days=D,
               quality=dict(n_customers=len(custs), gg_rows=len(gg), gg_rows_expected=len(custs) * D,
                            household_days_missing_or_nan=int(np.isnan(Y).sum()), rows_with_blank_values=nanhh,
                            negative_half_hours=neg, excluded=excluded, n_included=int(keep.sum()),
                            price_days_missing_evening=price_missing,
                            price_intervals=len(aemo), price_intervals_expected=D * 48,
                            rrp_min=float(min(v[0] for v in aemo.values())), rrp_max=float(max(v[0] for v in aemo.values())),
                            n_negative_rrp_intervals=int(sum(v[0] < 0 for v in aemo.values()))),
               groups=dict(median_annual_yield=float(med),
                           mean_yield_L=float(np.mean(mean_y[keep][groups == 0])),
                           mean_yield_H=float(np.mean(mean_y[keep][groups == 1])),
                           mean_capacity_L=float(np.mean([cap[c] for c, g in zip(ck, groups) if g == 0])),
                           mean_capacity_H=float(np.mean([cap[c] for c, g in zip(ck, groups) if g == 1]))),
               price=dict(evening_mean=float(np.nanmean(ev)), evening_quantiles={q: float(np.nanquantile(ev, q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)},
                          midday_mean=float(np.nanmean([pr[d]["midday"] for d in days]))),
               variants={})
    month = np.array([d.month for d in days])
    for tz_name, tq in TAU_Z.items():
        tau = float(np.nanquantile(ev, tq))
        z = (ev >= tau).astype(int)
        PZ, ncount = markov(z)
        hi, lo = float(np.nanmean(ev[z == 1])), float(np.nanmean(ev[z == 0]))
        mid = np.array([pr[d]["midday"] for d in days])
        for ty_name, theta in THETA_Y.items():
            if tz_name != "main" and ty_name != "main":
                continue
            key = f"z_{tz_name}|y_{ty_name}"
            a = audit_y(Yk, groups, z, theta)
            v = dict(tau_z=tau, tau_z_quantile=tq, P_Z=PZ, transition_counts=ncount, P_z1=float(z.mean()),
                     second_order_P_z1=second_order(z), price_high_mean=hi, price_low_mean=lo, price_ratio=hi / lo,
                     midday_over_low=float(np.nanmean(mid) / lo), y=a)
            # seasonality (P_Z, p_g by season)
            seas = {}
            for s, ms in SEASONS.items():
                m = np.isin(month, ms)
                zs = z[m]
                Ps, _ = markov(zs)
                yy = (Yk[:, m] >= theta).astype(float)
                yy[np.isnan(Yk[:, m])] = np.nan
                seas[s] = dict(P_Z=Ps, P_z1=float(zs.mean()),
                               p_L=float(np.nanmean(yy[groups == 0])), p_H=float(np.nanmean(yy[groups == 1])),
                               price_ratio=float(np.nanmean(ev[m][zs == 1]) / np.nanmean(ev[m][zs == 0])) if zs.any() and (zs == 0).any() else None)
            v["seasons"] = seas
            out["variants"][key] = v
    C.dump(out, "p4_data_audit.json")
    print(json.dumps({k: out[k] for k in ("period", "n_days", "groups", "price")}, indent=1))
    q = dict(out["quality"]); q["excluded"] = len(q["excluded"]); print(q)
    for k, v in out["variants"].items():
        print(k, "PZ", np.round(v["P_Z"], 3).tolist(), "ratio %.2f" % v["price_ratio"], "pL %.3f pH %.3f" % (v["y"]["L"]["p"], v["y"]["H"]["p"]),
              "disp %.1f/%.1f corr %.2f/%.2f" % (v["y"]["L"]["dispersion_index"], v["y"]["H"]["dispersion_index"],
                                                 v["y"]["L"]["mean_pairwise_corr"], v["y"]["H"]["mean_pairwise_corr"]),
              "P(y|prev1) %.2f P(y|prev0) %.2f" % (v["y"]["L"]["P_y1_given_prev1"], v["y"]["L"]["P_y1_given_prev0"]),
              "P(y|z1) %.2f P(y|z0) %.2f" % (v["y"]["L"]["P_y1_given_z1"], v["y"]["L"]["P_y1_given_z0"]))


if __name__ == "__main__":
    main()
