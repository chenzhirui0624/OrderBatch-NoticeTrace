# Fixed-state sensitivity to a charge per new call

Recorded at 12:15 UTC on December 23, 2026, after the fixed-state results and solver-replacement study. We have seen the endpoints of these curves. This addition is an explanatory, post hoc diagnostic. It does not measure a real network charge or provide new samples.

Use each of the 1,002 original bibliographic snapshots and all 219 primary release snapshots with the original Count cache, w, depth, slack and exact bytes. A client pays V + xM for volume V, fresh calls M, and a nonnegative charge x measured in equivalent bytes. Reuse is free. No cache changes during the calculation. Compare pure Count with the fewest bytes among minimum-call plans, with pure volume and with the best weighted plan at every nonnegative price. Count the lists on which both minima can be reached together, those requiring a trade and those where the open intervals admit a strictly intermediate slope. Account for zero and all breakpoint ties separately.

Use the classical Eisner–Severance method with rational prices. Keep the actual canonical plan at a crossing, including when neither neighboring interval returns it. Check every sampled price, all breakpoints and one interior price per adjacent interval against direct successor search. On small cases independently list all partitions and every pairwise nonnegative price intersection. Do not estimate setup charges from wall times or interpret a set of identical snapshots as a policy trajectory. Include negative and null results.

M. J. Eisner and D. G. Severance, https://doi.org/10.1145/321978.321982 .
L. Nemesch, S. Ruzika, C. Thielen and A. Wittmann, Section 3.1, https://doi.org/10.1007/s10898-025-01512-6 .
## Follow-up after the first curves, 12:19 UTC

Among the 1,002 bibliographic snapshots charge-first optimization at sufficiently
large x recovered 290,487 of 298,297 target bytes available for reduction on
the Count histories. That calculation allows a change in the number of groups.
Add the tighter variant which keeps the minimum call count **and** the minimum
number of groups at that call count. Use a minimum-count solution to reset the
budget at its group count. Minimize bytes after calls under this new budget.
On all 1,221 fixed states check the resulting cuts against the full successor
oracle. Then replay that rule on its own cache from the same cold starts, without
changing depth, byte limits or slack. Check both stages. Count fresh calls,
bytes, groups and changes of the canonical plan. Compare complete histories
within sources. Examine the two endpoints on the same snapshots separately.
No timing claim and no tuning.

A separate search for isolated optima on random tiny inputs did not produce
one. To exercise the exact-point rule, join two zero-slack subproblems with
opposite tie directions and rescale one to align their crossing. This 16-item
check is constructed for the purpose and kept out of the original small test
count. A second constructed case separates the two crossing prices.
