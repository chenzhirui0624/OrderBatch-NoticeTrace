# Changes

## 0.1.1

- Expose the dense and sparse algorithms in the same writer. Use `--solver`
  and `--no-probe` to select the four configurations directly.
- Add package metadata, a Python entry point for indexed reading and
  executable offline examples.
- Share endpoint, price-band and offer checks. Reject invalid boolean
  offsets before removing duplicate free offers.
- Count occupied leaf labels in the sparse planner. Reuse the same distance
  runs in the two dense Python solvers.
- Validate index headers, empty members and line boundaries. Check input
  metadata before creating an output directory.
- Extend tests to cover cross-language agreement, command-line options,
  price breakpoints and the four-key history construction.

## 0.1.0

Original implementation used with the archived experiment drivers.
