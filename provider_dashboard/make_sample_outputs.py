"""
make_sample_outputs.py   (Sharon's SAMPLE generator - NOT the real model)

Writes SAMPLE files into data/outputs/ with the exact names and columns from
CONTRACT v2.2 section 8, so the dashboard can be built before the AnyLogic model exists.

It is a small Python stand-in that follows the contract's routing rules
(feasible list of 5, 14-day style intake, appointment calendars, group exit,
recruiting timeline) on David's real data pack in data/pack/.
Every number it makes is SAMPLE ONLY. The four policies are simple rules:
  BASELINE      = nearest feasible provider
  EARLIEST_SLOT = feasible provider with the earliest appointment
  QTABLE        = coarse banded score (like a Q-table with low/medium/high bands)
  PPO           = exact reward-style score
v2.2 rules used: business-day waits (day 0 = Fri Jan 1 2027), slots spread Mon-Fri, backgroundShare,
patience checked before booking, only new patients use a seat, group exit re-routes only booked
requests, realized_access scores every request once (stuck requests count as misses).
When the real AnyLogic files exist, put them in data/outputs/ and set
data/DATA_SOURCE.txt to the word  model.

Run:  python make_sample_outputs.py
"""
import heapq
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
PACK = HERE / "data" / "pack"
OUT = HERE / "data" / "outputs"
(OUT / "experiments").mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- data pack
prov = pd.read_csv(PACK / "providers.csv", dtype={"zip": str}).set_index("provider_id")
members0 = pd.read_csv(PACK / "members.csv", dtype={"zip": str})
zips = pd.read_csv(PACK / "zips.csv", dtype={"zip": str})
std = pd.read_csv(PACK / "access_standards.csv").set_index("specialty")
mmp = pd.read_csv(PACK / "miles_member_provider.csv")
mzp = pd.read_csv(PACK / "miles_zip_provider.csv", dtype={"zip": str})

SPEC = prov["specialty"].to_dict()
GROUP = prov["group_name"].to_dict()
WEEKLY = prov["new_appts_per_week"].to_dict()
SEATED0 = members0.start_provider_id.value_counts().to_dict()
SEATS0 = {p: max(0, int(r.new_panel_seats) - int(SEATED0.get(p, 0))) for p, r in prov.iterrows()}   # v2.2 change 2
ROWCOL = {p: (r.grid_row, r.grid_col) for p, r in prov.iterrows()}
IN_NET0 = set(prov.index[prov.in_network == 1])
RECRUITABLE = set(prov.index[prov.recruitable == 1])
EXCLUDED = set(prov.index[prov.excluded == 1])
MAXMI = std["max_miles"].to_dict()
COST = std["visit_cost_usd"].to_dict()
RECSEATS = std["recruit_seats"].to_dict()
BY_SPEC = {s: [p for p in prov.index if SPEC[p] == s and p not in EXCLUDED] for s in std.index}

# miles lookups
MP = {}
for m_id, p_id, mi in mmp.itertuples(index=False):
    MP.setdefault(m_id, {})[p_id] = mi
ZP = {}
for z, p_id, mi in mzp.itertuples(index=False):
    ZP.setdefault(z, {})[p_id] = mi

NDAY = 470
BG_SHARE = 0.8
# scenario ids are fixed by CONTRACT v2.2 section 8
SCENARIOS = {
    "baseline": dict(description="No exit, no growth", growthPct=0, exitOn=False, exitGroup=""),
    "exit_pinecrest": dict(description="Pinecrest Medical Group (17 in network) leaves on day 120",
                           growthPct=0, exitOn=True, exitGroup="Pinecrest Medical Group"),
    "exit_westchester": dict(description="Westchester Medical Group (35 in network, the largest) leaves on day 120",
                             growthPct=0, exitOn=True, exitGroup="Westchester Medical Group"),
    "growth_20": dict(description="Enrollment grows 20% over the year", growthPct=20, exitOn=False, exitGroup=""),
    "exit_pinecrest_growth_20": dict(description="Pinecrest exit and 20% growth at once", growthPct=20, exitOn=True,
                                     exitGroup="Pinecrest Medical Group"),
}
DEFAULTS = dict(networkAnalysts=2, apptsPerWeekScale=1.0, routineWaitDays=30, gapThreshold=5, recruitSuccess=0.6,
                backgroundShare=BG_SHARE)
for _v in SCENARIOS.values():
    for _k, _x in DEFAULTS.items():
        _v.setdefault(_k, _x)
EXIT_DAY = 120
POLICIES = ["BASELINE", "EARLIEST_SLOT", "QTABLE", "PPO"]
SCEN_ID = {s: f"S{i + 1}" for i, s in enumerate(SCENARIOS)}
ANALYST_COST, RECRUIT_COST, SLOT_COST = 90000, 5000, 150     # SAMPLE optimization costs (David sets the real ones)

# ---- calendar: day 0 = Fri Jan 1 2027; waits are business days (Mon-Fri)
WEEKDAY = (4 + np.arange(NDAY)) % 7                      # Monday = 0
ISBD = WEEKDAY < 5
CUM = np.cumsum(ISBD)                                    # CUM[b] - CUM[a] = business days after a up to and including b


def bdb(a, b):
    return int(CUM[int(b)] - CUM[int(a)])


def deadline_day(req_day, limit):
    """First day on which the wait since req_day exceeds `limit` business days."""
    return int(np.searchsorted(CUM, CUM[int(req_day)] + limit + 1))


_PAT = {}


def week_pattern(n):
    """Slots per weekday Mon..Fri: slot k goes to weekday floor((k + 0.5) * 5 / n)."""
    if n not in _PAT:
        c = [0] * 5
        for k in range(n):
            c[int((k + 0.5) * 5 / n)] += 1
        _PAT[n] = np.array(c)
    return _PAT[n]


def slots_array(n):
    pat = week_pattern(n) if n > 0 else np.zeros(5, int)
    out = np.zeros(NDAY, int)
    out[ISBD] = pat[WEEKDAY[ISBD]]
    return out


def month_of(day):
    return int(min(12, day // 30.4167 + 1))


def build_candidates(spec, miles_to):
    """Providers of the right specialty within max_miles, sorted by miles then id."""
    lim = MAXMI[spec]
    c = [(mi, p) for p, mi in miles_to.items() if SPEC[p] == spec and p not in EXCLUDED and mi <= lim]
    c.sort()
    return c


def fallback_list(spec, miles_to):
    c = [(mi, p) for p, mi in miles_to.items() if SPEC[p] == spec and p not in EXCLUDED]
    c.sort()
    return c


# --------------------------------------------------------------------------- one run
def run(scenario, policy, seed, settings=None, keep_log=True):
    s = dict(SCENARIOS[scenario]) if settings is None else dict(settings)
    rng = np.random.default_rng(seed)
    routine = s["routineWaitDays"]

    # ---- people
    people = []
    for r in members0.itertuples(index=False):
        people.append(dict(id=r.member_id, spec=r.need_specialty, tier=r.need_tier, join=0,
                           start=r.start_provider_id if isinstance(r.start_provider_id, str) else None,
                           miles=MP.get(r.member_id, {}), row=r.grid_row, col=r.grid_col))
    n_join = rng.poisson(s["growthPct"] / 100 * 600)
    spec_pool = members0["need_specialty"].to_numpy()
    zw = zips.spawn_weight.to_numpy() / zips.spawn_weight.sum()
    for k in range(n_join):
        z = zips.iloc[int(rng.choice(len(zips), p=zw))]
        people.append(dict(id=f"N{k + 1:04d}", spec=str(rng.choice(spec_pool)),
                           tier="higher" if rng.random() < 80 / 600 else "standard",
                           join=int(rng.integers(0, 365)), start=None, miles=ZP[z.zip], row=z.grid_row, col=z.grid_col))
    for pp in people:
        pp["cand"] = build_candidates(pp["spec"], pp["miles"])
        pp["fall"] = fallback_list(pp["spec"], pp["miles"])
        pp["visited"] = {pp["start"]} if pp["start"] else set()
        pp["leave"] = pp["join"] + rng.exponential(30.4167 / 0.01)
        pp["patience"] = int(rng.uniform(20, 60))              # business days

    # ---- requests
    reqs = []
    for i, pp in enumerate(people):
        rate = (4 if pp["tier"] == "higher" else 2) / 365
        end = min(365, pp["leave"])
        n = rng.poisson(rate * max(0, end - pp["join"]))
        for d in rng.integers(pp["join"], max(pp["join"] + 1, int(end)), n):
            reqs.append((int(d), i))
    reqs.sort()

    # ---- provider calendars: slots, background bookings (own stream per provider: same seed -> same calendars)
    SL, BG, BK = {}, {}, {}
    cache = {}
    for p in prov.index:
        n = int(round(WEEKLY[p] * s["apptsPerWeekScale"]))
        if n not in cache:
            cache[n] = slots_array(n)
        SL[p] = cache[n]
        BG[p] = np.random.default_rng([seed, int(p[1:])]).binomial(SL[p], s["backgroundShare"])
        BK[p] = np.zeros(NDAY, int)

    active = set(IN_NET0)
    seats = dict(SEATS0)
    pending = {}
    in_case = set()
    activations = []
    esc_recent = []
    log = []
    flags = []

    def next_open(p, frm):
        a, b = frm + 1, min(NDAY, frm + 91)
        free = SL[p][a:b] - BG[p][a:b] - BK[p][a:b]
        idx = np.flatnonzero(free > 0)
        return int(a + idx[0]) if len(idx) else -1

    def feasible(pp, today):
        out = []
        for mi, p in pp["cand"]:
            if p not in active:
                continue
            est = p in pp["visited"]
            if not est and seats[p] <= 0:
                continue
            nd = next_open(p, today)
            if nd == -1:
                continue
            out.append((mi, p, nd, est))
            if len(out) == 5:
                break
        return out

    def choose(pp, lst, today):
        if policy == "BASELINE" or len(lst) == 1:
            return lst[0]
        if policy == "EARLIEST_SLOT":
            return min(enumerate(lst), key=lambda kv: (kv[1][2], kv[0]))[1]
        lim = MAXMI[pp["spec"]]
        best, best_sc = None, None
        for k, (mi, p, nd, est) in enumerate(lst):
            wait_n = bdb(today, nd) / routine
            seat_pen = 0.0 if est else 0.35 * (1 - seats[p] / max(1, SEATS0[p] + SEATED0.get(p, 0)))
            if policy == "PPO":
                sc = 0.5 * mi / lim + 1.0 * wait_n + seat_pen
            else:  # QTABLE: low / medium / high bands only
                band = lambda x: 0 if x < 0.34 else (1 if x < 0.67 else 2)
                sc = 0.5 * band(mi / lim) + 1.0 * band(wait_n) + (0 if est else 0.3 * band(seat_pen / 0.35))
            if pp["tier"] == "higher":
                sc -= 0.02 * k
            if best is None or sc < best_sc - 1e-9:
                best, best_sc = (mi, p, nd, est), sc
        return best

    def handle(rec, pp, today):
        """Route one request on `today` and fill the record."""
        lst = feasible(pp, today)
        if lst:
            mi, p, nd, est = choose(pp, lst, today)
            wait = bdb(rec["request_day"], nd)
            rec.update(provider_id=p, miles=mi, wait_days=wait, end_day=nd)
            if wait > pp["patience"]:                  # v2.2 change 4: patience checked BEFORE booking
                rec["outcome"] = "gave_up"
                rec["end_day"] = deadline_day(rec["request_day"], pp["patience"])
                return
            BK[p][nd] += 1                              # book(nd, newPatient = not established)
            if not est:
                seats[p] = max(0, seats[p] - 1)
                pp["visited"].add(p)
            rec["outcome"] = "seen"
            pending.setdefault(p, []).append((nd, rec, pp))
            return
        # escalate
        rec["outcome"] = "unmet"
        rec["provider_id"] = ""
        rec["miles"] = np.nan
        rec["wait_days"] = np.nan
        esc_recent.append((today, pp["spec"], pp))
        review = rng.triangular(1, 3, 7) * (2 / s["networkAnalysts"]) ** 0.5
        rec["end_day"] = int(today + review)
        if rng.random() < 0.5:
            for mi, p in pp["fall"]:
                if p in active:
                    nd = next_open(p, int(today + review))
                    if nd != -1:
                        BK[p][nd] += 1
                        seats[p] = max(0, seats[p] - 1)
                        rec.update(outcome="escalated_seen", provider_id=p, miles=mi,
                                   wait_days=bdb(rec["request_day"], nd), end_day=nd)
                        break

    # ---- main daily loop
    by_day = {}
    for d, i in reqs:
        by_day.setdefault(d, []).append(i)
    n_req = 0
    snaps = {}
    activated_by_month = {m: 0 for m in range(1, 13)}
    month_ends = {int(round(m * 30.4167)) - 1: m for m in range(1, 13)}
    for day in range(365):
        while activations and activations[0][0] <= day:
            _, p = heapq.heappop(activations)
            active.add(p)
            seats[p] = int(RECSEATS[SPEC[p]])           # v2.2 change 3
            activated_by_month[month_of(day)] += 1
        if s["exitOn"] and day == EXIT_DAY:
            gone = {p for p in active if GROUP[p] == s["exitGroup"]}
            active -= gone
            for p in gone:
                for nd, rec, pp in pending.pop(p, []):
                    if nd > day:                        # v2.2 change 9: only future bookings are re-routed
                        BK[p][nd] -= 1
                        pp["visited"].discard(p)
                        handle(rec, pp, day)            # same record, original request_day
                    else:
                        pending.setdefault("done", []).append((nd, rec, pp))
        if day > 0 and day % 30 == 0:
            recent = [(sp, pp) for d0, sp, pp in esc_recent if day - d0 <= 30]
            for sp in std.index:
                grp = [pp for s0, pp in recent if s0 == sp]
                if len(grp) > s["gapThreshold"]:
                    r0 = np.mean([pp["row"] for pp in grp])
                    c0 = np.mean([pp["col"] for pp in grp])
                    pool = [p for p in BY_SPEC[sp] if p in RECRUITABLE and p not in active and p not in in_case]
                    if pool:
                        p = min(pool, key=lambda q: (ROWCOL[q][0] - r0) ** 2 + (ROWCOL[q][1] - c0) ** 2)
                        in_case.add(p)
                        if rng.random() < s["recruitSuccess"]:
                            out_d, con_d, cred_d = rng.uniform(1, 10), rng.uniform(15, 30), rng.uniform(15, 20)
                            share = rng.triangular(0.25, 0.5, 1.0)
                            tot = out_d + max(con_d, share * con_d + cred_d) + rng.uniform(0, 15)
                            heapq.heappush(activations, (day + min(60, tot), p))
        for i in by_day.get(day, []):
            pp = people[i]
            n_req += 1
            rec = dict(request_id=n_req, member_id=pp["id"], need_tier=pp["tier"], specialty=pp["spec"],
                       request_day=day, outcome="", provider_id="", miles=np.nan, wait_days=np.nan, end_day=day)
            handle(rec, pp, day + 1)                    # 1-day plan intake
            log.append(rec)
        if day in month_ends:
            m = month_ends[day]
            geo = avail = n_act = 0
            for pp in people:
                if pp["join"] > day or pp["leave"] < day:
                    continue
                n_act += 1
                cands = [p for mi, p in pp["cand"] if p in active]
                if cands:
                    geo += 1
                    for p in cands:
                        if (p in pp["visited"] or seats[p] > 0):
                            nd = next_open(p, day)
                            if nd != -1 and bdb(day, nd) <= routine:
                                avail += 1
                                break
            d0 = int(round((m - 1) * 30.4167))
            act = list(active)
            tot_slots = sum(int(SL[p][d0:day + 1].sum()) for p in act)
            tot_used = sum(int((BG[p][d0:day + 1] + BK[p][d0:day + 1]).sum()) for p in act)
            snaps[m] = dict(members=n_act, geo=geo / max(1, n_act), avail=avail / max(1, n_act),
                            active_providers=len(active), util=min(1.0, tot_used / max(1, tot_slots)))

    # ---- realized_access (v2.2 section 8): every request is scored ONCE.
    df = pd.DataFrame(log)
    maxmi = df.specialty.map(MAXMI)
    ok = ((df.outcome == "seen") & (df.miles <= maxmi) & (df.wait_days <= routine)).to_numpy()
    sc_day = []
    for r, good in zip(df.itertuples(index=False), ok):
        dl = deadline_day(r.request_day, routine)
        sc_day.append(int(r.end_day) if good else int(min(r.end_day, dl)))
    df["ok"] = ok
    df["scored_day"] = sc_day
    df["scored_month"] = [month_of(x) for x in sc_day]
    df["req_month"] = df.request_day.map(month_of)

    run_id = f"{SEATS_TAG}{SCEN_ID.get(scenario, 'X')}-{policy}-{seed}"
    rows = []
    for m in range(1, 13):
        d = df[df.req_month == m]
        sc_m = df[df.scored_month == m]
        seen = d[d.outcome.isin(["seen", "escalated_seen"])]

        def acc(x):
            return round(float(x.ok.mean()), 4) if len(x) else np.nan
        denom = max(1, snaps[m]["members"])
        rows.append(dict(
            run_id=run_id, scenario=scenario, policy=policy, seed=seed, month=m,
            members=snaps[m]["members"], requests=len(d),
            geo_adequacy=round(snaps[m]["geo"], 4), appt_availability=round(snaps[m]["avail"], 4),
            realized_access=acc(sc_m),
            realized_access_higher=acc(sc_m[sc_m.need_tier == "higher"]),
            realized_access_standard=acc(sc_m[sc_m.need_tier == "standard"]),
            avg_wait_days=round(seen.wait_days.mean(), 2) if len(seen) else np.nan,
            avg_miles=round(seen.miles.mean(), 2) if len(seen) else np.nan,
            gave_up_rate=round((d.outcome == "gave_up").mean(), 4) if len(d) else np.nan,
            escalations=int(d.outcome.isin(["unmet", "escalated_seen"]).sum()),
            unmet_need=int((d.outcome == "unmet").sum()),
            utilization=round(snaps[m]["util"], 4),
            cost_per_member_month=round(seen.specialty.map(COST).sum() / denom, 2),
            active_providers=snaps[m]["active_providers"], recruits_activated=activated_by_month[m]))
    kpi = pd.DataFrame(rows)
    post = df[df.scored_day >= EXIT_DAY]
    kpi.attrs["post_exit_access"] = float(post.ok.mean()) if len(post) else np.nan
    kpi.attrs["recruits"] = sum(activated_by_month.values())
    if keep_log:
        df["run_id"] = run_id
        df["policy"] = policy
        df["request_id"] = [f"{run_id}-R{int(k):05d}" for k in df.request_id]
        df["miles"] = df["miles"].round(0)
        df["wait_days"] = df["wait_days"].round(0)
    return kpi, df


SEATS_TAG = ""


def year(k):
    w = np.maximum(k.requests.to_numpy(), 1)
    f = lambda c: float(np.average(k[c].fillna(k.realized_access).fillna(0), weights=w))
    return dict(realized_access=f("realized_access"), realized_access_higher=f("realized_access_higher"),
                realized_access_standard=f("realized_access_standard"),
                avg_wait_days=float(k.avg_wait_days.mean()), gave_up_rate=float(np.average(k.gave_up_rate.fillna(0), weights=w)),
                escalations=int(k.escalations.sum()), cost_per_member_month=float(k.cost_per_member_month.mean()))


def _job(a):
    sc, pol, seed, st = a
    k, _ = run(sc, pol, seed, settings=st, keep_log=False)
    return dict(sc=sc, pol=pol, seed=seed, y=year(k), post=k.attrs["post_exit_access"], rec=k.attrs["recruits"])


if __name__ == "__main__":
    import time
    from multiprocessing import Pool
    t0 = time.time()
    N_MC = int(__import__("os").environ.get("N_MC", 40))
    pool = Pool(2)
    kpis, logs = [], []
    for sc in SCENARIOS:
        for pol in POLICIES:
            k, l = run(sc, pol, 42)
            kpis.append(k)
            logs.append(l[["run_id", "request_id", "member_id", "need_tier", "specialty", "request_day", "outcome",
                           "provider_id", "miles", "wait_days", "policy"]])
            print(f"{sc:26s} {pol:14s} access={k.realized_access.mean():.3f} geo={k.geo_adequacy.mean():.3f} "
                  f"wait={k.avg_wait_days.mean():.1f} gave_up={k.gave_up_rate.mean():.3f} "
                  f"esc={k.escalations.sum()} recruits={k.recruits_activated.sum()}  ({time.time() - t0:.0f}s)", flush=True)
    kpi = pd.concat(kpis)
    kpi.to_csv(OUT / "kpi_monthly.csv", index=False)
    pd.concat(logs).to_csv(OUT / "requests_log.csv", index=False)

    # ---- scenario_settings.csv: Diego owns the real one; this has the same columns and scenario names
    rows = [dict(scenario=sc, description=v["description"], exitOn=v["exitOn"], exitGroup=v["exitGroup"],
                 exitDay=EXIT_DAY if v["exitOn"] else "", growthPct=v["growthPct"], backgroundShare=BG_SHARE)
            for sc, v in SCENARIOS.items()]
    pd.DataFrame(rows).to_csv(HERE / "data" / "scenario_settings.csv", index=False)

    # ---- Monte Carlo
    jobs = [(sc, pol, seed, None) for sc in SCENARIOS for pol in POLICIES for seed in range(1, N_MC + 1)]
    res = pool.map(_job, jobs, chunksize=4)
    mc = pd.DataFrame([dict(scenario=r["sc"], policy=r["pol"], seed=r["seed"], **r["y"]) for r in res]).round(4)
    mc.to_csv(OUT / "experiments" / "monte_carlo.csv", index=False)
    print("monte carlo done", time.time() - t0, flush=True)

    # ---- compare runs (same seeds 42-46 for every scenario and policy)
    jobs = [(sc, pol, seed, None) for sc in SCENARIOS for pol in POLICIES for seed in range(42, 47)]
    res = pool.map(_job, jobs, chunksize=4)
    pd.DataFrame([dict(scenario=r["sc"], policy=r["pol"], seed=r["seed"], **r["y"]) for r in res]).round(4).to_csv(
        OUT / "experiments" / "compare_runs.csv", index=False)

    # ---- sensitivity (PPO, exit_pinecrest, 20 seeds per value)
    grid_ = {"growthPct": [0, 10, 20, 30], "routineWaitDays": [7, 14, 30, 45],
             "apptsPerWeekScale": [0.5, 1.0, 1.5, 2.0], "networkAnalysts": [1, 2, 3, 4, 5],
             "recruitSuccess": [0.2, 0.6, 1.0], "gapThreshold": [1, 5, 10, 20],
             "backgroundShare": [0.5, 0.7, 0.8, 0.9]}
    jobs, keys = [], []
    for par, vals in grid_.items():
        for v in vals:
            st_ = dict(SCENARIOS["exit_pinecrest"]); st_[par] = v
            for sd in range(1, 21):
                jobs.append(("exit_pinecrest", "PPO", sd, st_)); keys.append((par, v))
    res = pool.map(_job, jobs, chunksize=4)
    sd_ = pd.DataFrame({"parameter": [k[0] for k in keys], "value": [k[1] for k in keys],
                        "acc": [r["y"]["realized_access"] for r in res]})
    sens = sd_.groupby(["parameter", "value"], sort=False).acc.agg(
        realized_access_mean="mean", realized_access_p05=lambda x: np.percentile(x, 5),
        realized_access_p95=lambda x: np.percentile(x, 95)).reset_index()
    sens.round(4).to_csv(OUT / "experiments" / "sensitivity.csv", index=False)
    print("sensitivity done", time.time() - t0, flush=True)

    # ---- optimization (OptQuest stand-in: 50 random designs, 3 seeds each; minimize total cost s.t. access after exit >= target)
    # SAMPLE: the sample model's access level is lower than the real 90% target, so the sample target is the
    # median of the designs tried, only so that the dashboard has feasible and infeasible points to draw.
    rng = np.random.default_rng(7)
    designs = [dict(apptsPerWeekScale=round(float(rng.uniform(0.5, 2.0)), 2), networkAnalysts=int(rng.integers(1, 6)),
                    gapThreshold=int(rng.integers(1, 21)), recruitSuccess=0.6) for _ in range(50)]
    jobs = []
    for d in designs:
        st_ = dict(SCENARIOS["exit_pinecrest"]); st_.update(d)
        for sd in (1, 2, 3):
            jobs.append(("exit_pinecrest", "PPO", sd, st_))
    res = pool.map(_job, jobs, chunksize=3)
    base_slots = sum(int(round(WEEKLY[p])) for p in IN_NET0) * 52
    opt = []
    for it, d in enumerate(designs, 1):
        r3 = res[(it - 1) * 3:it * 3]
        post = float(np.mean([r["post"] for r in r3]))
        recs = float(np.mean([r["rec"] for r in r3]))
        extra = max(0.0, d["apptsPerWeekScale"] - 1.0) * base_slots
        cost = d["networkAnalysts"] * ANALYST_COST + recs * RECRUIT_COST + extra * SLOT_COST
        opt.append(dict(iteration=it, **d, total_cost=round(cost), realized_access_after_exit=round(post, 4)))
    opt = pd.DataFrame(opt)
    target = float(opt.realized_access_after_exit.median())
    opt["feasible"] = opt.realized_access_after_exit >= target
    opt = opt[["iteration", "apptsPerWeekScale", "networkAnalysts", "gapThreshold", "recruitSuccess", "total_cost",
               "realized_access_after_exit", "feasible"]]
    opt.to_csv(OUT / "experiments" / "optimization.csv", index=False)
    print(f"optimization done; SAMPLE feasibility target = {target:.4f}", flush=True)

    # ---- calibration (day-one checks from the pack itself)
    tg = pd.read_csv(PACK / "calibration_targets.csv")
    seated = members0.start_provider_id.notna()
    no_range = 0
    for r in members0[~seated].itertuples(index=False):
        c = [p for mi, p in build_candidates(r.need_specialty, MP.get(r.member_id, {})) if p in IN_NET0]
        no_range += (len(c) == 0)
    model = {"members_day1": len(members0), "members_seated_day1": int(seated.sum()),
             "avg_miles_seated_day1": round(float(members0.loc[seated, "start_miles"].mean()), 2),
             "unseated_no_provider_in_range": int(no_range), "unseated_providers_full": int((~seated).sum() - no_range)}
    pd.DataFrame({"metric": tg.metric, "target": tg.target_value, "model_value": [model[m] for m in tg.metric]}).to_csv(
        OUT / "experiments" / "calibration.csv", index=False)

    # ---- RL training log (SAMPLE curves, shaped like the real training log)
    rr = np.random.default_rng(3)
    base = kpi[(kpi.scenario == "baseline") & (kpi.policy == "BASELINE")]
    a0, w0 = float(base.realized_access.mean()), float(base.avg_wait_days.mean())
    rl = []
    for pol, gain, speed in (("QTABLE", 0.006, 70), ("PPO", 0.009, 110)):
        for ep in range(1, 301):
            frac = 1 - np.exp(-ep / speed)
            acc = a0 - 0.05 * (1 - frac) + gain * frac + rr.normal(0, 0.008)
            rl.append(dict(policy=pol, episode=ep, seed=1000 + ep,
                           total_reward=round(-250 + (250 - 160) * frac + rr.normal(0, 7), 1),
                           realized_access=round(float(np.clip(acc, 0, 1)), 4),
                           avg_wait_days=round(w0 + 3 * (1 - frac) + rr.normal(0, 0.2), 2),
                           avg_miles=round(5.0 + 1.5 * (1 - frac) + rr.normal(0, 0.1), 2),
                           gave_up_rate=round(max(0, 0.03 * (1 - frac) + rr.normal(0, 0.003)), 4)))
    pd.DataFrame(rl).to_csv(OUT / "rl_training_log.csv", index=False)

    (HERE / "data" / "DATA_SOURCE.txt").write_text("sample")
    print("all sample files written", time.time() - t0, flush=True)
