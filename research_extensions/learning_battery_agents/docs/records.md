# Reproduction and trace dictionary

The Git branch carries summary tables and code. The archives contain controller outputs without the electricity or radio source files. After extracting to the directory containing the Makefile, run the commands inside each HOW_TO_CHECK file or run `make audit` on all four archives. Use a separate checkout for regeneration to avoid overwriting evidence. Same simulation day and seed appear across treatments; do not pool them as independent draws.

* DER_agents_initial.zip — train and main
* DER_agents_stress.zip — controls, reserve, sensitivity, reach and pilot
* DER_agents_dispatch.zip — final, protected and price
* DER_agents_holdout.zip — holdout, the fresh assignments only

Each outputs/*.csv phase table is one row per trajectory. The first nine integers, joined by underscores, are its filename prefix in runs/. `bench.py` encodes the experiment grid. READONLY=1 python src/bench.py holdout recomputes its phase table from the corresponding unpacked archive. `make summarize` needs only the phase tables.

1. year is 10, 11 or 12 for the July-starting year. Score days 119 to 363, i.e. the last 245 of 364 days from July 2. Same sites across all years.
2. seed determines synthetic household friction, assignment of radio traces, transaction windows, group outages, preparation rotation and initial exploration.
3. local 0 uses the last 28 complete cost curves; 1 regresses on the same observations.
4. rank 0 uses discounted means; 1 blends recent energy and history; 2 adds a pooled residual to 1; 3 and 4 remove debt adjustments from 2 and 1; 5 disables group silence adjustment on 2; 6 uses a same-evening persistence estimate; 7 adds a residual to 6; 8 and 9 reuse a received 16:30 charging receipt on top of 6 and 7. Rank 10 takes the square root of 8's clipped volume estimate before the link and price factors. It is a simple control inspired by the previous review.
5. slots is the maximum number of different evening addresses per half-hour. Not a deadline model.
6. radio 0 is perfect; 1 consumes FIT bits; 2 additionally applies shared synthetic outages.
7. scale is the request in percent. Payments scale with the target.
8. tariff 0 is dynamic .86/1.21, 1 high only, 2 low only. 10/20/30 use increasing priority price penalties .60/.70/.80 in place of .50. All use the same maximum price and daily cap.
9. storage 0 no special action; 1,2,12 retain up to .5,1,6 AC kWh from 14:00 until 17:00 in BOTH trajectories. 100 uses .05 instead of .25 kWh grants. For codes above 1000, the thousands are the trigger index and hundreds are the address budget in groups of four. 4 groups denotes the protected budget variant, not 16 addresses. 19 means daily. Other indices are the 1-based columns of triggersYY.txt. Trigger columns are ordered afternoon PV (14:00–16:30), ExtraTrees, net PV from 06:00, PV from 06:00, net PV from 14:00, PV from 12:00, repeated for 15%, 25%, 10% training alarms. E.g., 2300 is the learned gate with 12 invitations; 4300 is the fixed 06:00–16:30 PV gate with 12. No precharge during warm-up.

## runs/PREFIX.csv, no header, zero-based, 980 rows

* 0–4 day, slot, target, incremental net load before dispatch compared with the no-event twin, sum of continuous available headroom on the realized trajectory. Headroom is a diagnostic, never a feature.
* 5–8 executed additional discharge, signed reduction, capped credit, miss flag.
* 9–12 evening invitations, replies incl. declines, grants incl. one retry, ACK sends.
* 13–15 evening payment for this interval, cumulative reserved amount including preparation, daily cap.
* 16–19 heard refusals, high-priced offers, invitations blocked by a group outage, executed kWh with missing confirmation.
* 20–23 start-of-day miss debt, polling debt, controlled net purchases before the extra dispatch, no-event net purchases. Negative values of net purchases are exports.
* 24–25 present only for preparation policies: 16:30 purchases in kWh and preparation packet attempts, recorded once on the first row of the day. Add 0.65 times column 24 to column 13 for total payment. All cash amounts use normalized units.

## runs/PREFIX_homes.csv, 256 rows

0 index; 1 dispatched kWh; 2 total receipts including prep; 3 controlled and 4 reference bill with ordinary discharge wear; 5 incremental commanded discharge wear and discomfort; 6,7 initial and final inventory gap against the twin; 8 receipts minus incremental costs with an inventory correction of 0.4 per kWh; 9 fleet MSE over heard offers repeated across households. Costs of unmodeled service, hardware and privacy are excluded. All data are simulated.

## Common pitfalls

`credit` includes partial days capped separately at each target. `full` credits only complete days. `net` is the signed uncapped evening reduction. `net_window` subtracts additional 16:30 charging energy from that amount only, not a 24-hour balance. `gross` is command energy. `importfail` clips aggregate exports before differencing under the original dispatch. It is not a controller retuned to an import-only tariff. `floor` counts intervals, not days, with insufficient continuous headroom on the realized path. The miss counter and each of these diagnostics include all 245 days. Intervals in paired.csv are conditional on fixed calendars and ignore repeated model selection.
