# Visualization gate

Require diagrams for multiple systems, state transitions, failure recovery or
complex dependencies. If no trigger applies, record why in the turn log and proceed.

## Specification

Trace each critical flow across system boundaries. Show the happy path, failure
and recovery where applicable.
Show decisions, user-visible outcomes and observable evidence. Distinguish expected
from observed behavior. Keep diagrams above the unchanged requirements seed.

## Plan

Show execution order, integration points and verification checkpoints. Label stable
local Ticket IDs. Match the inventory exactly. Draw arrows from prerequisite to
dependent. A diagram cannot authorize parallel work.

## Verification

- Mark unresolved decisions by step. Give risk, evidence needed and owner or ticket.
  Label unknowns.
- Embed diagrams with text equivalents. For separate assets follow [artifacts](artifacts.md)
  and verify relative links. Use portable images where inline syntax cannot display.
- In the target format, render and visually inspect each saved diagram at reading
  width. Check contrast, clipped or overlapping labels and arrow direction. Trace
  paths against inputs and acceptance tests. Source alone cannot pass.
- Record document, diagram IDs, renderer, SHA-256 of reviewed files, coverage, gaps and result
  in the turn log. Reuse only matching evidence. Recheck changed inputs or links.
  Repair missing, stale or unreadable diagrams and repeat. If blocked, stop the phase
  and report the exact gap.
