> **BLUF:** Recommended: option B. Build a simple threshold controller first,
> then add a small FAM-inspired layer that actually changes the mode. The
> trade-off is a few extra hours in exchange for keeping the research hook.

---

## Alternatives Considered

| Option | What it is | Gain | Cost |
| :--- | :--- | :--- | :--- |
| A. No FAM | Smoothed load score with thresholds and hysteresis | Least work, easiest to debug | Loses the plasticity theme and the Gribkova link |
| **B. Thresholds plus optional FAM** | A, plus a toggleable matrix that biases the mode before a turn | Demo works if FAM fails; FAM effect is visible by toggling it | Needs a readout rule and a feature extractor |
| C. FAM as core (current spec) | FAM presented as replacing the classifier | Strongest story | Unsupported: the matrix is never read, and it does not address cross-user drift |

## FAM verdict

The closed loop does not need the FAM.

- Spec section 5.3 picks the mode from the load score alone. The weight matrix
  is never read, so it only drives the heatmap.
- The section 7 test expects the FAM to trigger `MODE_B` on turn 4. No rule in
  the spec does that.
- Per-user baseline normalization is what handles differences between users.

If kept, the FAM needs:

1. **A readout:** score the planned turn as `W[:, overload] · x_planned` and
   lower the mode thresholds when the score is high.
2. **A feature extractor:** derive `x(t)` from the agent's transcript and timing.
3. **Defined indicators:** say how the outcome column is chosen, and what a
   falling load does to the weights.
4. **Honest naming:** call it "FAM-inspired". The published FAM was built for
   spatial navigation and one-shot learning in a foraging agent.
5. **A caveat:** the current mode shapes `x(t)`, so learned associations are
   confounded with the policy.
