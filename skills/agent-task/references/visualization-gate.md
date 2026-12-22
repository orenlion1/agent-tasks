# Phase gates

Before completion or reuse run Python 3 [traceability](../scripts/validate_traceability.py)
with `--review` per `--help`. Follow linked requirements. Stop on drift.

**Visual review**

Require diagrams for multiple systems, state transitions, failure recovery or
complex dependencies. If no trigger applies, record why in the turn log and proceed.

## Specification

Above the intact seed, trace the happy path, failure and applicable recovery
across systems. Show decisions, visible outcomes and observable evidence.
Separate expectations from observations.

## Plan

Show order, integration and verification with local Ticket IDs. Match the inventory exactly.
Draw arrows from prerequisite to dependent. No parallel authority is implied.

## Verification

- Mark unresolved steps, risks, evidence needed, owner or ticket and unknowns.
- Embed diagrams with text equivalents. For separate assets follow [artifacts](artifacts.md)
  and verify relative links. Use portable images where inline syntax cannot display.
- In the target format, render and visually inspect each saved diagram at reading
  width. Check contrast, clipped or overlapping labels and arrow direction. Trace
  paths against inputs and acceptance tests. Source alone cannot pass.
- Record document, diagram IDs, renderer, SHA-256 of reviewed files, coverage, gaps and result
  in the turn log. Reuse only matching evidence. Recheck changed inputs or links.
  Repair missing, stale or unreadable diagrams and repeat. If blocked, stop the phase
  and report the exact gap.
