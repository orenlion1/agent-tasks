---
name: release-plugin
description: Release this repository's plugin when the user says "release plugin" or asks to publish a new agent-tasks plugin version. Use only in the agent-tasks source repository; bump synchronized version metadata, complete the protected release and tag workflow, generate curated GitHub release notes, and refresh the local Codex and Claude Code plugin installations.
---

# Release Plugin

Release `agent-tasks` from its protected default branch and prove the source version, repository
tag, release workflow, published GitHub Release object and notes, and installed plugin versions
agree.

## Authority

Treat an explicit `release plugin` request as authority for this repository's complete release
path: version-file edits, validation, commit and push, pull-request creation, protected merge,
annotated tag creation and push, release-workflow verification, GitHub Release object creation and
publication, release-note generation, and the documented Codex and Claude Code plugin updates. It does not
authorize bypassing protection, moving or deleting tags, force pushes, publishing unrelated
packages, or changing another repository.

Use this skill only when the repository root contains `VERSIONING.md`, `VERSION`,
`scripts/validate-versions.js`, and the `orenlion1/agent-tasks` GitHub remote. Otherwise stop and
report that this is not the agent-tasks source repository.

## Release

1. Read `VERSIONING.md` completely and use its current release instructions as the source of
   truth. Inspect the current branch, worktree, remote, `origin/main`, open pull requests, reachable
   semantic-version tags, existing GitHub Releases, and GitHub authentication before mutation.
2. Require a clean protected `main` synchronized exactly with `origin/main`. Do not stash, reset,
   clean, overwrite, or include unrelated work. Stop if release-owned files are already modified or
   if durable release state conflicts.
3. Resolve the target stable SemVer:
   - Require `VERSION` to equal the greatest reachable stable SemVer tag. Stop on missing, ahead,
     behind, or otherwise ambiguous version/tag state instead of guessing which release to advance.
   - Save the current `VERSION` as `PREVIOUS_VERSION` before selecting the new target.
   - Use a target version explicitly supplied by the user when it is greater than `VERSION`.
   - Otherwise choose the next patch version. For example, `1.2.3` becomes `1.2.4`.
   - Stop if the target is not stable SemVer, is not greater than the current version, or already
     exists as a local or remote tag.
4. Create a short-lived `release/<version>` branch from the verified `origin/main`. Run
   `.agents/skills/release-plugin/scripts/bump_version.py --version <version>` to update `VERSION`,
   all source/distributed plugin/package/marketplace manifests, and source/distributed metadata
   for `agent-task` together. Keep carried skill metadata unchanged. Only Skill Sync updates
   the runtime packages pinned in `policy/skill-sync/workflow-skills.json`.
5. Update every current-version reference that consumers or tests use, including pinned installer
   examples in `README.md`, `skills/README.md`, `VERSIONING.md`, and version contract tests. Preserve
   historical release evidence whose version is intentionally historical. Run
   `node scripts/validate-versions.js` and inspect the complete diff before continuing.
6. Run every validation command in release step 2 of `VERSIONING.md`. The version preparation is
   incomplete unless all repository, skill, Node, package, formatting, and skill-validation gates
   pass.
7. Apply [publication security](../../../SECURITY.md) before each push and before publishing
   release notes. Check Secret scan and Trusted institutional data on the exact head and
   the exact tag push. Missing, skipped or stale results block publication.
   Commit only release-owned files using the repository's configured GitHub identity. Push the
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
11. Generate, publish, and verify the GitHub Release object only after the tag-triggered workflow
    succeeds. A pushed tag and a successful `Verify Release` workflow do not create a GitHub Release
    object; do not claim release completion until this publication read-back succeeds:
    - Keep the previous stable version from step 3. Create a draft with
      `RELEASE_TITLE="Agent Tasks $RELEASE_VERSION"` and
      `RELEASE_COMPARE_URL="https://github.com/orenlion1/agent-tasks/compare/${PREVIOUS_VERSION}...${RELEASE_VERSION}"`,
      `gh release create "$RELEASE_VERSION" --verify-tag --generate-notes --notes-start-tag
      "$PREVIOUS_VERSION" --draft --title "$RELEASE_TITLE"`. Set
      `RELEASE_NOTES_FILE="$(mktemp)"`, then read its generated body into a temporary
      `RELEASE_NOTES_FILE` with
      `gh release view "$RELEASE_VERSION" --json body --jq .body > "$RELEASE_NOTES_FILE"` for
      curation. The generated body is source material, not a substitute for review.
    - Rewrite the body as concise, user-facing notes similar to the reference release format: lead
      with a one-sentence summary; put `## Behavior change` first when applicable; only include
      sections supported by the tag range, such as `## Reliability and platform`, `## Evals and validators`,
      `## Docs and portability`, and `## Thanks`; link verified issues or pull requests and mention
      contributors only when the tag-range evidence supports them. Do not paste a raw commit log.
      End with the exact `Full Changelog: $RELEASE_COMPARE_URL` line covering the previous stable
      tag through the new tag.
    - Replace the draft body and publish it with
      `gh release edit "$RELEASE_VERSION" --notes-file "$RELEASE_NOTES_FILE" --draft=false`.
      Read it back with `gh release view "$RELEASE_VERSION" --json tagName,name,body,isDraft,isPrerelease,publishedAt,url`.
      Require `tagName == "$RELEASE_VERSION"`, `name == "$RELEASE_TITLE"`, and a non-empty curated
      body containing the exact line `Full Changelog: $RELEASE_COMPARE_URL` with no unresolved
      placeholders, plus `isDraft: false`, `isPrerelease: false`, and a non-empty `publishedAt`.
      If a release already exists for the target tag, stop rather than overwrite it.
12. Follow README step 6:
    - Run `codex plugin marketplace upgrade agent-tasks`, then use
      `codex plugin list --json --marketplace agent-tasks` for version read-back of
      `agent-tasks@agent-tasks`. Without the marketplace name, Codex 0.180.0 can spend minutes
      downloading the whole remote plugin catalog.
    - Run `claude plugin update agent-tasks@agent-tasks`, then use `claude plugin list --json` for
      version read-back.
    Require both installed versions to equal the tag. If either installed host or plugin is absent,
    report that installer update as incomplete rather than claiming the release is fully hydrated.
13. Report the previous and new versions, preparation PR URL and head, merge SHA, annotated tag and
    peeled SHA, release workflow URL/conclusion, published GitHub Release URL and notes read-back,
    Codex and Claude Code installed-version evidence, tests run, and any remaining gap.

## Stop Conditions

Stop without claiming completion when any of these occurs:

- version sources disagree before or after the bump;
- the worktree contains overlapping or ambiguous changes;
- the target tag exists, the PR head changes, or protected merge cannot complete;
- a GitHub Release already exists for the target tag;
- a required test or the `Verify Release` workflow does not succeed;
- the tag does not peel to the verified merge SHA; or
- the GitHub Release cannot be published or its notes read-back does not match the tag and
  publication state; or
- either requested installer update or version read-back fails.

Never repair these conditions by weakening a gate, force-pushing, moving a tag, deleting user work,
or editing installed plugin files directly.

## Verification

- [ ] `VERSION`, every manifest, and installed skill metadata equal the new stable SemVer.
- [ ] Pinned installer documentation and current-version tests name the new version.
- [ ] The protected preparation PR merged from the exact reviewed head with all gates successful.
- [ ] The annotated tag peels to the exact protected-main merge revision.
- [ ] The `Verify Release` workflow succeeded for that tag and revision.
- [ ] The published GitHub Release object has curated, evidence-backed notes, the expected compare
      link, and `isDraft: false` / `isPrerelease: false` / non-empty `publishedAt` read-back.
- [ ] Codex and Claude Code version read-back both equal the released tag.
