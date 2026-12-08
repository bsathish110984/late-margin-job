# Late margin job: triage, fallback and escalation

A **simulated case study** from a Quant Developer's point of view. A clearing house's end-of-day margin calculation will not finish before its deadline. All data is synthetic.

![Margin computed over time and shortfall by response](late_margin_job.png)

## Setup
- 400 members; true margin per member is lognormal, so a few members are very large (seed 42, 2,000 simulated days)
- Job needs about 105 minutes on 8 workers, but late input data leaves only 80 minutes
- Bigger portfolios take longer to compute
- Today's margins are about 20% above yesterday's (a volatile day), with member-level scatter of 8%
- Members not finished by the deadline get a fallback: yesterday's margin, plus an optional 25% buffer

## Results (average over 2,000 days)
| Response | Margin computed fresh | Shortfall (% of required) | Worst-day shortfall | Over-collection | Members short |
|---|---|---|---|---|---|
| As is (ID order) | 73.7% | 4.28% | 8.61% | 0.00% | 95 |
| Largest first | 90.8% | 1.51% | 4.38% | 0.00% | 187 |
| Largest first + 25% buffer | 90.8% | 0.09% | 0.29% | 0.52% | 50 |
| Same + 12 workers (burst) | 99.9% | 0.00% | 0.08% | 0.01% | 1 |

With 12 workers, every member finished on time on 91% of days.

## Reading
- Ordering the work by size covers more of the risk before the deadline. It leaves more small members on the fallback, but they matter less.
- A buffer on the fallback removes most of the remaining shortfall at the cost of over-collecting 0.52% of required margin.
- Extra capacity solves most of the problem, but the cost of burst capacity is not modelled.
- Reconcile afterwards: rerun the unfinished members and settle any difference.

## Run it
```bash
pip install -r requirements.txt
python late_margin_job_sim.py
```

## Limits
No dependencies between jobs, no failures or retries, a simple runtime model, a buffer chosen by hand, and no governance rules about whether a fallback is allowed. Real procedures are set by the clearing house's rulebook and risk committee.

## Possible extensions
Dependencies between steps, a fallback tied to volatility, cost of burst capacity, retry and failure modelling.

*For learning purposes, not financial advice.*
