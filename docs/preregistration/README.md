# Preregistration

`experiment_spec_v1.0.md` is the specification frozen before implementation. It is
byte-identical to the file that governed all reported experiments.

`experiment_spec_v1.1.md` is the published version: v1.0 plus a Version History appendix.
It is a procedural clarification only — it records that step 4 was split into 4a
(diagnostic quantification) and 4b (learning). The comparison set, the decision thresholds
δ_W and δ_p, the data split, and the test protocol are unchanged from v1.0.

This is verifiable:

    diff experiment_spec_v1.0.md experiment_spec_v1.1.md

The diff contains 13 added lines and **0 deleted lines**, so v1.1 is an append-only
revision of v1.0. The stored diff is `v1.0_to_v1.1.diff`.
