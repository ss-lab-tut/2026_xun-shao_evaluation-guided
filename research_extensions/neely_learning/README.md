# Neely recommendation-game factorial experiment

Reference: M. J. Neely, A Lyapunov Optimization Approach to Repeated Stochastic Games, arXiv:1310.2648v3, Fig. 1, sections II-F and V. https://arxiv.org/pdf/1310.2648

The first game uses the published utility matrices, private recommendations and weighted log objective. The second is an illustrative repeated DER public-good game constructed for this experiment. Two homes each can export one unit at cost 2 or 2.5. Only the manager knows the independently drawn low/high shortage (probability one half). With 0, 1 or 2 exports, the common benefit per home is respectively (0,5,5) or (0,2,7). Utility is 3 plus benefit minus own export cost. The objective is the sum of logs of one plus each mean utility. The additive 3 is part of the specification and influences fairness. No intertemporal battery dynamics. Units are dimensionless.

## Reproduce

Compile run.cpp with g++ -std=c++17 -O3 and run the executable with argument 1000 in an empty output directory. Run analyze.py there with numpy, pandas and scipy. Repeat in a separate directory with argument 10000. V=10000 was run first, then V=1000 to check finite-horizon queue effects. Values of V are reported separately. Each run uses 24 paired random seeds, 100,000 rounds per seed, identical random streams for all treatments, and disjoint windows of 10,000, 70,000 and 20,000 rounds. The final window is evaluated while agents are still updating and exploring.

## Treatments

Mode 0 uses Neely section V with signed auxiliary utility queues (48) and individual deviation queues (62). Both the known state-dependent utility function and executed actions are observable by the manager in every arm. In all modes queues update on executed play. The original baseline assumes compliance. Mode 1 estimates the joint executed-action distribution conditional on state and both recommendations and maximizes the expected Neely score under that distribution. It begins with one compliance pseudocount. Mode 2 uses the original score plus precisely the exploration schedule of mode 1. Modes 1 and 2 explore with probability min(0.2,2/sqrt(1+t/10)). The change is a tabular online response model, with the Neely scheduler retained.

The home switch either implements its recommendation or estimates its own realized utility for each (recommendation,action) by a sample average and selects an epsilon-greedy action. Untried actions are optimistic. Each learner uses only its own recommendation, action and payoff; fixed agents have the same available observations. No reward for matching a label. Learning homes are allowed to refuse or act without a request. All modes share the same action sets, payoffs and objective.

## Reading the outputs

objective is the fairness function of window-average payoffs. follow is the mean fraction of individual recommendations followed. Gaps are calculated separately per seed before averaging, in payoff units per round, taking the worse player. cce_gap permits a constant deviation; action_ce_gap permits a deviation conditional on the realized action. signal_gain compares the best fixed mapping from received messages to actions to actual play. obey_gap compares that same mapping to literal obedience holding the other player's realized actions fixed. Each comparison weights by message frequency. Repeated strategic deviations that change the manager's future decisions are outside these empirical audits. Small empirical regrets are not convergence guarantees.

summary.txt and V10000/summary.txt contain the regional-game and original-game results. The factorial interaction on the objective is joint minus operator-only minus homes-only plus baseline. Its paired 95% Student interval quantifies seed variability within this simulator. The CCE-constrained numerical reference independently reproduces the payoffs printed in the original paper to four decimals. Its optimum constrains deviations before seeing a message. A finite evaluation window with positive CCE deviation gain can exceed that optimum.
