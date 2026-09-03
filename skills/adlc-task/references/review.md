# Five-Axis Code Review

A five-axis review evaluates a change through five independent lenses:

1. **Correctness** — Does it satisfy the requirements, handle edge cases and errors, and have meaningful tests?

2. **Readability and simplicity** — Can another engineer understand it easily? Are names clear, control flow direct, and abstractions justified?

3. **Architecture** — Does it respect module boundaries, existing patterns, dependency direction, and ownership? Does a refactor actually remove complexity rather than relocate it?

4. **Security** — Are inputs validated, authorization enforced, secrets protected, outputs safely encoded, and external data treated as untrusted?

5. **Performance** — Does it avoid N+1 queries, unbounded work, blocking operations, unnecessary rendering, and excessive allocation?

The point is that "tests pass" only addresses part of correctness. Code may work while still being insecure, unnecessarily complex, architecturally damaging, or too slow.

## Finding Severity

- **Critical:** Blocks merge because of issues such as data loss, vulnerabilities, or broken behavior.
- **Required (no prefix):** Must be fixed before merge.
- **Optional/Consider:** Worthwhile but non-blocking.
- **Nit:** Minor preference or polish.
- **FYI:** Information only.

A change is ready when it improves overall code health—not when it is theoretically perfect—and all Critical and Required findings are resolved.

## Procedure

1. State the intended behavior before examining the implementation.
2. Review tests first to understand the claimed contract.
3. Review implementation and runtime evidence across all five axes.
4. Label every finding with one severity above.
5. Resolve all Critical and Required findings, rerun affected checks, and record the findings and
   their resolution with the change's evidence.
