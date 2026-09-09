---
name: release-plugin
description: Release this repository's plugin when the user says "release plugin" or asks to publish a new agent-tasks plugin version. Use only in the agent-tasks source repository; bump synchronized version metadata, complete the protected release and tag workflow, and refresh the local Codex and Claude Code plugin installations.
---

# Release Plugin

Release `agent-tasks` from its protected default branch and prove the source version, repository
tag, release workflow, and installed plugin versions agree.

## Authority

Treat an explicit `release plugin` request as authority for this repository's complete release
path: version-file edits, validation, commit and push, pull-request creation, protected merge,
annotated tag creation and push, release-workflow verification, and the documented Codex and Claude
Code plugin updates. It does not authorize bypassing protection, moving or deleting tags, force
pushes, publishing unrelated packages, or changing another repository.

Use this skill only when the repository root contains `VERSIONING.md`, `VERSION`,
`scripts/validate-versions.js`, and the `orenlion1/agent-tasks` GitHub remote. Otherwise stop and
report that this is not the agent-tasks source repository.

## Release

1. Read `VERSIONING.md` completely and use its current release instructions as the source of
   truth. Inspect the current branch, worktree, remote, `origin/main`, open pull requests, reachable
   semantic-version tags, and GitHub authentication before mutation.
2. Require a clean protected `main` synchronized exactly with `origin/main`. Do not stash, reset,
   clean, overwrite, or include unrelated work. Stop if release-owned files are already modified or
   if durable release state conflicts.
3. Resolve the target stable SemVer:
   - Require `VERSION` to equal the greatest reachable stable SemVer tag. Stop on missing, ahead,
     behind, or otherwise ambiguous version/tag state instead of guessing which release to advance.
   - Use a target version explicitly supplied by the user when it is greater than `VERSION`.
   - Otherwise choose the next patch version. For example, `1.2.3` becomes `1.2.4`.
   - Stop if the target is not stable SemVer, is not greater than the current version, or already
     exists as a local or remote tag.
4. Create a short-lived `release/<version>` branch from the verified `origin/main`. Run
   `.agents/skills/release-plugin/scripts/bump_version.py --version <version>` to update `VERSION`,
   all six plugin/package/marketplace manifests, and `skills/agent-task/SKILL.md` together.
5. Update every current-version reference that consumers or tests use, including pinned installer
   examples in `README.md`, `skills/README.md`, `VERSIONING.md`, and version contract tests. Preserve
   historical release evidence whose version is intentionally historical. Run
   `node scripts/validate-versions.js` and inspect the complete diff before continuing.
6. Run every validation command in release step 2 of `VERSIONING.md`. The version preparation is
   incomplete unless all repository, skill, Node, package, formatting, and skill-validation gates
   pass.
7. Commit only release-owned files using the repository's configured GitHub identity. Push the
   release branch, open a pull request that records the target version and verification evidence,
   wait for the required `Tests` check, and confirm the PR is cleanly mergeable.
8. Immediately before merging, read back the PR head SHA and use protected squash merge with
   `--match-head-commit <verified-head-sha>`. Stop if the head changed, checks regressed, branch
   protection blocks the merge, or any required review is missing.
9. Fetch `origin/main`, verify the local checkout fast-forwards to the merge commit, rerun the
   release gates on that exact revision, and confirm `HEAD == origin/main`. Create one annotated tag
   with `git tag -a <version> <verified-origin-main-sha> -m "Release <version>"`, then push only that
   tag.
10. Read back both the tag object and its peeled commit. Require them to identify the intended
    version and exact protected-main revision. Wait for the tag-triggered `Verify Release` workflow
    and require a successful conclusion for that same SHA. A pushed tag or queued workflow is not
    release completion.
11. Follow README step 6:
    - Run `codex plugin marketplace upgrade agent-tasks`, then use `codex plugin list --json` for
      version read-back of `agent-tasks@agent-tasks`.
    - Run `claude plugin update agent-tasks@agent-tasks`, then use `claude plugin list --json` for
      version read-back.
    Require both installed versions to equal the tag. If either installed host or plugin is absent,
    report that installer update as incomplete rather than claiming the release is fully hydrated.
12. Report the previous and new versions, preparation PR URL and head, merge SHA, annotated tag and
    peeled SHA, release workflow URL/conclusion, Codex and Claude Code installed-version evidence,
    tests run, and any remaining gap.

## Stop Conditions

Stop without claiming completion when any of these occurs:

- version sources disagree before or after the bump;
- the worktree contains overlapping or ambiguous changes;
- the target tag exists, the PR head changes, or protected merge cannot complete;
- a required test or the `Verify Release` workflow does not succeed;
- the tag does not peel to the verified merge SHA; or
- either requested installer update or version read-back fails.

Never repair these conditions by weakening a gate, force-pushing, moving a tag, deleting user work,
or editing installed plugin files directly.

## Verification

- [ ] `VERSION`, every manifest, and installed skill metadata equal the new stable SemVer.
- [ ] Pinned installer documentation and current-version tests name the new version.
- [ ] The protected preparation PR merged from the exact reviewed head with all gates successful.
- [ ] The annotated tag peels to the exact protected-main merge revision.
- [ ] The `Verify Release` workflow succeeded for that tag and revision.
- [ ] Codex and Claude Code version read-back both equal the released tag.
