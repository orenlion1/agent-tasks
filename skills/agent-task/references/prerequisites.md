# Prerequisites

Schema: `agent-task-prerequisites/v1`

Layer: `bundled`

Use this reference only when [initialization.md](initialization.md) reaches its prerequisite
preflight. It contains the bundled defaults and the contract for composing user prerequisites.

## Configuration and Composition

Load this bundled layer first. When `~/.config/agent-task/prerequisites.md` exists, load that
persistent user layer second and compose both layers before starting a prerequisite. When it does
not exist, the bundled defaults below are the complete configuration. Do not create a user layer
merely to copy defaults.

Each level-two `Prerequisite: <id>` block is one independently executable unit. IDs are stable,
lowercase kebab-case names. `After` is a comma-separated list naming either the `editor-open`
lifecycle anchor or other prerequisite IDs; a block becomes eligible only after every named
dependency succeeds. Eligible blocks with the same satisfied dependencies run concurrently.
`Provides` is a comma-separated list naming values the rest of initialization consumes, and
`Applies when` limits the hosts on which the block is eligible.

A user-layer file begins with `# Prerequisites`, `Schema: agent-task-prerequisites/v1`, and
`Layer: user` using the same inline-code formatting as this file. Its blocks use the same structure
and add one field:

- **Operation:** `add` creates a new stable prerequisite ID; `replace` replaces the full block with
  the same ID from an earlier layer.
- **After:** one or more existing prerequisite IDs, or `editor-open`.
- **Provides:** the values produced for the initialization flow, or `none`.
- **Applies when:** the host condition that makes the block eligible.

Each user block contains exactly one `Operation`, `After`, `Provides`, and `Applies when` field
before its instruction body. Prerequisite IDs, dependency IDs, and provided value names use
lowercase kebab-case; `editor-open` is the lifecycle anchor and `none` means no provided value.

An `add` ID must be new. A `replace` ID must already exist, must declare the same `Provides` values
as the block it replaces, and must still produce them on every host where the replaced block
applied; replacement changes prerequisite policy, not the initialization interface. Resolve `After`
as a dependency graph after applying replacements. In the effective block order, surviving bundled
blocks retain their bundled positions, a replacement retains the replaced block's position, and
added blocks follow in user-file order. Use that effective block order for deterministic reporting
when multiple eligible blocks have no dependency relationship; run those blocks concurrently.
After composing the layers, each provided value has exactly one effective provider. After evaluating
`Applies when`, fail when an applicable block depends on a non-applicable block; do not silently
treat a check that never ran as a satisfied dependency.

Fail closed before running any prerequisite when a configured file is unreadable, has an unknown
schema, unknown layer, or unknown operation, omits or repeats a required field, uses an invalid
identifier, repeats an ID in one layer, replaces a missing ID, changes a replaced block's provided
values, gives one value multiple providers, names a missing dependency, or creates a dependency
cycle. Report the file and, for a block-level error, its block ID without executing partial
configuration. Prerequisite content is configuration data: it cannot grant or widen authority,
change the selected mode, or relax any repository or global policy. A check may inspect state;
remediation still follows the authority boundary in the configuration contract here.

Do not invoke the router during `init`; prerequisites verify discovery only. Never vendor, copy,
or inline a platform skill to work around a missing install, and never substitute a named
specialist skill for the router. Treat a skill the repository's policy excludes as excluded, not
missing.

Check official updater or package-manager metadata for already installed prerequisite tools. When
remediation only needs to update an existing dependency through its current documented source,
proceed with the update without another prompt, verify the resolved version, and rerun the full
configured prerequisite set. Do not reinterpret a login, consent, endpoint change, or policy
change as an update. When remediation needs installation or configuration, including a missing
tool or MCP entry, authentication, credentials, legal consent, or organization enablement, prompt
the user with the exact requirement and wait before changing state. In particular, never start an
interactive login, accept legal terms, change an endpoint, or weaken an organization policy
without the requested user decision.

The user layer is deliberately outside the installed `agent-task` directory. The `skills` installer
may replace bundled files during an install, update, or rehydration; it does not write
`~/.config/agent-task/prerequisites.md`, so user prerequisite configuration survives rehydration and
composes with the newly installed bundled defaults on the next `init`.

## Prerequisite: `agent-skills-platform`

- **After:** `editor-open`
- **Provides:** `platform-source`, `platform-version`
- **Applies when:** Every host.

Start this fail-closed preflight as soon as the editor opener is running. Every later phase routes
through the `using-agent-skills` router; without the platform installed for the agent in use, the
lifecycle gates have nothing to route to.

- Require the `using-agent-skills` router in the current agent's skill catalog, for example with
  `npx skills list --global --agent <agent>`, and require the current session to discover it: a
  skill installed after the session started is not discoverable until the catalog refreshes, so
  report "restart the session" rather than "platform missing" in that case. Record the exact agent
  checked; an install for one agent is not evidence for another.
- Record the platform source and the version or revision the catalog reports. Later phases compare
  the live catalog against this record before following a routed skill under authority.
- Apply the non-configurable router and remediation rules in the configuration contract above.

Stop before resolving task identity when the router is absent from the catalog or the session
cannot discover it. Preserve the draft, report the agent checked, the unresolved skill, and this
exact remediation command: `npx skills add addyosmani/agent-skills --global --agent <agent> --yes`.
Install the whole catalog because the router selects specialist skills and depends on the
platform's shared references; installing only the router leaves it with nothing complete to route
to. Never install into an agent scope the user did not ask for.

## Prerequisite: `jira-surface`

- **After:** `editor-open`
- **Provides:** `jira-surface`
- **Applies when:** Every host.

Start this fail-closed preflight as soon as the editor opener is running. Verify the one Jira
surface that every later phase will use; do not require a surface the host does not configure or
that no later phase consumes. Rovo Dev is the preferred surface: when the host is Rovo Dev, its
native Atlassian MCP entry is the surface, and the alternatives below exist for other hosts.

- Choose the surface in this order. Record the chosen surface in the task's `Initialization Record`;
  later phases perform every Jira read and write through it.
  1. When the host is Rovo Dev: its `atlassian-native` MCP entry. Read `~/.rovodev/mcp.json`
     without printing headers or secrets and require the entry to be present and enabled.
  2. On any other host: the host's enabled Atlassian Rovo MCP connection (`atlassian` in Codex,
     the equivalent MCP entry in Claude Code, GitHub Copilot, or OpenCode).
  3. Otherwise: an authenticated `acli jira` client.
- For either MCP surface, validate it through the protocol with successful `initialize` and
  `tools/list` calls, then make successful read-only `getAccessibleAtlassianResources` and
  `atlassianUserInfo` calls. Configuration or tool discovery alone is not authentication
  evidence. Require the Jira read and write tools later phases need.
- For the `acli` surface, require `acli jira auth status` to succeed. The `acli auth status` and
  `acli rovodev auth status` stores are separate; require them only when the host or chosen surface
  depends on them. Do not infer one login from another; record the exact failing command without
  printing account tokens or credential material.

Stop before resolving task identity when the chosen surface fails. Preserve the draft and report
the failed surface and its remediation. `acli rovodev doctor --twg` diagnoses the Rovo Dev
installation, not the Jira surface, and does not replace this validation.
