# Paper 1 — state before the submission-blocker fixes

Recorded 2026-08-13, immediately before the four submission blockers identified in the TSG
audit were repaired. **`PAPER1_SUBMISSION_SHA256.txt` is not overwritten**: it records the
*scientific* state, which these fixes do not touch.

## State at this point

| | |
|---|---|
| freeze manifest | **54/54 PASS** |
| `manuscript/main.tex` | sha256 `879909289ab0841d2e6e016d504b14789c2a8f91dd340102a16017cad405c9d6` |
| `manuscript/main.pdf` | sha256 `222282ae67adf8161ad774f8a410a7e29b5110967ed26b2cdde62c8b7d22bcdd`, 6 pages |
| `release/` | commit `79915ff`, git clean, 22 tests pass |

## What the fixes are permitted to change

Only the four blockers, plus one verified rounding slip:

1. §II Related Work and the reference list — currently the placeholder
   *"[Citations to be completed.]"* with no bibliography at all.
2. Proposition 2's proof, currently deferred to a supplement that does not exist.
3. The author block, currently `\thanks{Author affiliation and funding to be completed.}`.
4. The repository statement, currently containing `[repository URL to be completed]`.
5. `+2.35%` → `+2.34%` in the scalability paragraph (exact value 2.3448%).

## What they may not change

No experiment, no result file, no figure, no scientific claim, no scope. Papers 2, 3 and 4 are
untouched. Funding is deliberately omitted and is not to be invented.

Both `main.tex` and `main.pdf` will change as a consequence of items 1–5; every result file
hashed in `PAPER1_SUBMISSION_SHA256.txt` other than those two must still verify afterwards.
