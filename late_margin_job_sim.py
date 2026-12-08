"""Simulated case: a clearing house's end-of-day margin job will miss its deadline.
What does a quant developer do? All data is synthetic."""
import heapq
import numpy as np
import matplotlib.pyplot as plt

MEMBERS, DAYS, SEED = 400, 2000, 42
WORKERS, BURST_WORKERS = 8, 12
BUDGET = 80.0              # minutes left before the deadline after late input data
FULL_RUN = 105.0           # minutes the whole job needs on 8 workers on an average day
STRESS, IDIO = 0.20, 0.08  # average margin increase today vs yesterday, and member-level scatter
BUFFER = 0.25              # add-on applied to yesterday's margin when the fresh run is missing

def run_day(rng):
    today = 10 * rng.lognormal(0, 1.3, MEMBERS)                       # true margin per member, $M
    yesterday = today / np.clip(1 + STRESS + IDIO * rng.standard_normal(MEMBERS), 0.5, None)
    raw = np.sqrt(today) * rng.lognormal(0, 0.3, MEMBERS)              # bigger portfolios take longer
    runtime = raw / raw.sum() * WORKERS * FULL_RUN * rng.lognormal(0, 0.10)
    return today, yesterday, runtime

def schedule(order, runtime, workers):
    """Greedy list scheduling. Returns each member's finish time (inf if never started)."""
    free = [0.0] * workers
    heapq.heapify(free)
    finish = np.full(len(runtime), np.inf)
    for i in order:
        t = heapq.heappop(free)
        finish[i] = t + runtime[i]
        heapq.heappush(free, finish[i])
    return finish

SCENARIOS = {
    "As is (ID order)":              dict(order="id",    workers=WORKERS,       buffer=0.0),
    "Largest first":                 dict(order="size",  workers=WORKERS,       buffer=0.0),
    "Largest first + 25% buffer":    dict(order="size",  workers=WORKERS,       buffer=BUFFER),
    "Same + 12 workers (burst)":     dict(order="size",  workers=BURST_WORKERS, buffer=BUFFER),
}
res = {k: dict(done=[], fresh=[], short=[], over=[], members_short=[]) for k in SCENARIOS}
grid = np.arange(0, 131)
curves = {"As is (ID order)": np.zeros(len(grid)), "Largest first": np.zeros(len(grid))}

rng = np.random.default_rng(SEED)
for _ in range(DAYS):
    today, yesterday, runtime = run_day(rng)
    for name, s in SCENARIOS.items():
        order = np.arange(MEMBERS) if s["order"] == "id" else np.argsort(-today)
        finish = schedule(order, runtime, s["workers"])
        ok = finish <= BUDGET
        used = np.where(ok, today, yesterday * (1 + s["buffer"]))
        total = today.sum()
        r = res[name]
        r["done"].append(ok.all()); r["fresh"].append(today[ok].sum() / total)
        r["short"].append(np.maximum(today - used, 0).sum() / total)
        r["over"].append(np.maximum(used - today, 0).sum() / total)
        r["members_short"].append((today - used > 1e-9).sum())
        if name in curves:
            curves[name] += np.array([today[finish <= t].sum() / total for t in grid]) / DAYS

print(f"{'Scenario':30}{'all done':>9}{'fresh %':>9}{'short %':>9}{'worst day':>10}{'over %':>8}{'members short':>14}")
for k, r in res.items():
    print(f"{k:30}{np.mean(r['done']):9.0%}{np.mean(r['fresh']):9.1%}{np.mean(r['short']):9.2%}"
          f"{np.max(r['short']):10.2%}{np.mean(r['over']):8.2%}{np.mean(r['members_short']):14.0f}")
for k, c in curves.items():
    print(f"{k}: share of margin computed by the deadline {c[int(BUDGET)]:.1%}; by minute 60 {c[60]:.1%}")

BG, INK, MUTED, BLUE, ORANGE = "#0B1220", "#F4F6FB", "#A9B6CF", "#3987e5", "#d95926"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "text.color": INK,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#33415E",
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 13})
fig, (a, b) = plt.subplots(2, 1, figsize=(8, 10), dpi=135)
fig.suptitle("Late margin job: simulated case study", fontsize=20, fontweight="bold")
a.plot(grid, curves["As is (ID order)"] * 100, color=ORANGE, lw=2.5, label="As is (ID order)")
a.plot(grid, curves["Largest first"] * 100, color=BLUE, lw=2.5, label="Largest first")
a.axvline(BUDGET, color=INK, ls="--", lw=1.2)
a.text(BUDGET + 2, 45, "deadline", color=INK, fontsize=12)
a.set(title="Share of total margin computed fresh, over time", xlabel="Minutes after the job starts",
      ylabel="% of total margin")
a.legend(frameon=False, loc="lower right")
names = list(SCENARIOS)
vals = [np.mean(res[n]["short"]) * 100 for n in names]
bars = b.bar(["As is", "Largest\nfirst", "Largest first\n+ buffer", "Same +\n12 workers"], vals,
             color=[ORANGE, ORANGE, BLUE, BLUE], width=0.6)
b.bar_label(bars, fmt="%.2f%%", padding=4, color=INK)
b.set(title="Average margin shortfall, % of total required", ylabel="% of required margin")
b.margins(y=0.2)
fig.tight_layout()
fig.savefig("late_margin_job.png")
