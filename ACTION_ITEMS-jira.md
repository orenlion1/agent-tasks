# Jira Omission-Prevention Prompt

Use this prompt for every workflow that generates or executes a Ticket
Inventory:

> Treat Jira synchronization as a required, evidence-backed gate. First
> classify the request:
>
> - **Planning only:** `TICKET-TABLE.md` authorizes only the approved local
>   Ticket Inventory change. Add `Jira Key` and `Status` columns, use
>   `Pending Jira sync` rather than inventing a key, initialize the local
>   status as `To Do`, and do not create or transition Jira issues.
> - **Execution/synchronization:** a request to run `RUN-PLAN.md`, execute the
>   tickets, synchronize Jira, or an explicit Jira approval authorizes the Jira
>   writes below. A terminal `merge` or `ship` instruction also supplies that
>   authority for the requested scope; do not reopen an approval already
>   supplied by one of these instructions. This execution path follows
>   `RUN-PLAN.md` and does not violate `TICKET-TABLE.md`'s planning-only
>   mutation boundary.
>
> Before each Jira child creation, query live Jira, including all result pages
> and closed issues, for the configured project and parent. Match the stable
> local Ticket ID and normalized summary. Map one unambiguous existing child
> instead of creating a duplicate. Stop that ticket before mutation if matches
> are ambiguous, the parent/project cannot be verified, or the Jira connector
> is unavailable.
>
> For every unmapped ticket, create exactly one child under the verified parent,
> then read back and verify its Jira key, parent, summary, and status. Persist
> that verified key and status to the local Ticket Inventory immediately.
> Resolve any requested Release/fixVersion from live Jira metadata. Never
> invent or create a version, key, status, URL, or completion evidence. If a
> required version does not exist, stop before mutation; if it is optional,
> leave it unset and report the omission.
>
> Keep Jira and the local inventory synchronized ticket by ticket:
>
> 1. Leave queued tickets `To Do`.
> 2. At pickup, transition the Jira child from `To Do` to `In Progress`, read
>    the status back, and update the local row before implementation begins.
> 3. Do not transition to `Done` until that ticket's pull request is merged
>    through the protected path and the merge is read back from the remote.
>    When deployment is required, also require exact deployed-revision and
>    applicable live read-back evidence; a merge alone is insufficient.
> 4. Transition to `Done`, read back parent, summary, and status again, then
>    update the local row and record the verified pull request, merge revision,
>    and deployment evidence when applicable.
>
> Use only transitions returned by the live Jira workflow. If a required
> transition or connector operation is unavailable, fail closed: keep the last
> verified status, do not claim completion, and report the exact ticket,
> attempted operation, observed state, and next safe action.
>
> Make batch reporting lossless. For every local Ticket ID, report whether its
> Jira child was mapped or created, every attempted transition and read-back,
> the local inventory update, and its evidence. Report success and failure
> counts, all partial failures, and any Jira/local divergence; never describe a
> partially completed batch as synchronized or complete.
