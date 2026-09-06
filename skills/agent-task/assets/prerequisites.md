# Prerequisites

Schema: `agent-task-prerequisites/v2`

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
- Never vendor, copy, or inline a platform skill to work around a missing install, and never
  substitute a named specialist skill for the router. Treat a skill the repository's policy
  excludes as excluded, not missing.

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
