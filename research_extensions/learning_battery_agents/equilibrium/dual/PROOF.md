# Where equilibrium survives

The assumptions of [the reference mechanism](../reentry/PROOF.md) apply. No empirical result establishes the correctness of the inputs in an actual HEMS.

## The game and the information boundary

The leader announces the ranking algorithm, update rule (including exploration), and a price schedule in advance. A household can skip an offered top-up or reduce any received discharge grant in 0.25 kWh quanta, repeatedly, with re-entry. No fines. Neither the physical demand/PV inputs nor the independently logged reception status, reference battery, reference report, ranker, learning reward or synthetic reference feeder meter can be changed by its **realized discharge choice**. The references share real exogenous inputs but never use the discretionary deviation to retrain the issuer. This includes the omission flag, local forecasts, budget ledger and day-end TD reward. Reports are computed by trusted code, not strategic messages. Participation is within a subscribed population.

For any fixed exogenous trace and learner seeds, two paths that agree on external inputs but disagree on actual actions have identical reference states by induction. Thus an individual's future schedule and payoffs from any given plan are independent of other agents' discretionary decisions. They interact operationally through competition for grants, but do not face strategic peer externalities in the follower game. The actual feeder sees reduced service when someone refuses. This design gives up dispatch corrections using that refusal. A fallback reallocation is not certified here.

## Incentives and a sharp boundary

Write X for total evening grant, D for withheld volume, x and d for their four-vectors. Use the previous definition of G and R, k ≤ K = .23, floor l=.86, preparation price .50. Let the bonus multiplier be f ∈ [0,1]. The evening payment is

    T_f(d) = l (X−D) + f [R(x)−R(d)].

At f=1 the loss from refusing relative to compliance, adjusted by the inventory potential, is at least (K−k)D. Sum the interval comparisons using the two-slope potential and the exact terminal value as proved previously. For any behavior strategy and any sample path, compliance is a best response. At a reached recommendation one can condition the same inequality on the history and recommendation. The strategy profile of compliance is a pure Nash equilibrium of the household strategy game, and its point mass satisfies both CE and CCE. Neither non-degenerate correlation, off-path sequential rationality for arbitrary histories, strategic telemetry, nor simultaneous convergence follows. The aggregator is a committed leader and is not a player in this CE.

For the entire multiplier family a universal guarantee cannot be extended to f<1. Let the battery have .25 kWh, no contemporaneous self-use, and receive a .25 kWh grant. In the next peak slot .25 kWh of demand exhausts any saved energy and there are no further grants. Then G=.95×.25, R(x)=.32×.25, k=.23. Refusal wins by .08(1−f), including wear. At the boundary f=1 the household is indifferent. This is a worst-case example, not a claim that every simulated household is at the boundary.

**Strict version.** Add ε per actual kWh and ε per accepted eligible 1 kWh top-up. Reserve at 1.18+ε and .50+ε before dispatch. Keep all daily deposits and carry ceilings the same. In a deviation, opportunities are a subset of the reference permissions. If m authorized purchases are missed, the cumulative payoff loss is at least ε(m+sum D) plus the previous nonnegative terms. Every real departure on an otherwise reached path costs strictly more for ε>0. The same strategy can still differ at unreachable histories. We replay ε=.01 with new authorizations, not merely an accounting change. We do not claim strictness if an operator is free to change future permissions in response to departures.

## Conditional leader solution

For each trace, an ex-post follower oracle propagates every reachable charge level and its best cumulative utility; the action set includes both preparation choices when available and the Cartesian product of all partial grants. Terminal value .4 per usable kWh. We merge states within rounding at 1e−9 kWh. The total household utility of the recovered path is checked by a separate forward replay. Equal-utility paths use full compliance when within 1e−9; otherwise there is a deterministic traversal tie-break. The resulting energy and payment at f<1 use the simultaneous optimal responses, not an all-compliance forecast. This is a finite perfect-foresight diagnostic. Strategic agents do not forecast an actual year with this accuracy.

The leader chooses one of 15 policy configurations and 7 multipliers, subject to at most 24 missed days in each design assignment, with or without the additional requirement of no profitable compliance deviations. Minimize average payment + w times average transmissions. Uniform weights on the observed scenarios. The selected policy is evaluated unchanged on the second 16 assignments per year. The finite Stackelberg calculation is exact relative to the given response selection, menu, finite scenarios, information and numerical tolerance. For unprotected prices even a best response can be a refusal, so the compliance recommendation need not be a CE. A separate strict-contract sensitivity is outside the 105-choice menu. No global Stackelberg optimum over arbitrary policies or prior distributions is claimed.

## Why the household can learn too easily

After seeing a first grant of size x>0 the rehearsal uses historical net load on prior days for an isolated grant of that size from the current reference inventory. The next-day meter is simulated locally. Set g equal to avoided normal costs plus the residual potential of the withheld energy. The supervised payoff label per kWh at f=1 is

    l − k − g/x + max(0,g/x + K − l) ≥ K − k.

Every sampled k is strictly below K. Thus one such label is enough to learn the sign. The subsequent paired daily label for all versus zero evening delivery has the same lower bound. A favorable prior or direct calculation can replace the learner. Estimating **when battery headroom returns** is the distinct prediction task with operational value. No access to upcoming commands is used for decisions; current-day labels are consumed only on subsequent days.
