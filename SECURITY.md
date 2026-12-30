# Publication security

Report suspected exposures privately to the repository owner. Use GitHub private
vulnerability reporting if enabled. Never post credentials, identifiers, raw logs,
fingerprints or sensitive paths in an issue, pull request, or CI log. Revoke or rotate
exposed credentials first. Preserve restricted evidence and follow GitHub's
[sensitive data removal procedure](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Before pushing

Keep task documents, logs, runtime evidence and local profiles outside published
Git objects. Use approved private document storage for authorized snapshots.
Use synthetic test inputs. Review model output, generated assets, commit messages,
authors, refs, tags, release notes and PR text as publication content. Leave out agent
session links and home directory paths that name a person. The scanners block both.

Use a full clone, Python 3.11+, Git, Bash and Gitleaks 8.30.1. From a reviewed
revision containing these tools, run the following commands.

```sh
python3 -I scripts/scan-institutional-data.py --staged
bash scripts/check-disclosure.sh --require-private-fingerprints
bash scripts/install-disclosure-hook.sh origin/main
"$(git config --get core.hooksPath)/check-public-text" /absolute/path/to/proposed-text
```

The first command checks the index with public rules unless the private environment
variable is provided. The full preflight runs Gitleaks on reachable history and
scans the index and history for institutional data. Stage intended changes and run
again after committing. Ignored and unstaged working files are outside these checks.
Run from a trusted checkout. The hook installer copies committed scanner files
into the common Git directory, preserving unrelated hook configurations by stopping
on conflicts. Refresh after approved policy or scanner changes. The hook includes
outgoing ref names. Never bypass it to publish a finding.

## GitHub text

[GitHub text](.github/workflows/github-text.yml) scans PR, issue and comment text from the owner
and collaborators when it is posted or edited, and all existing text, reviews and releases daily.
It detects text already on GitHub, where edit history can retain it, so check drafts first with
the installed hook's `check-public-text FILE`. To locate a finding, run
`python3 scripts/scan-github-text.py --repository OWNER/REPO --show-locations` locally with
the private fingerprints in the environment. Never use that option in a public log.

[CodeQL](.github/workflows/codeql.yml) analyzes workflows, JavaScript and Python once the
repository is public. Until then its analysis is skipped. The **Require CodeQL** ruleset blocks a
merge to `main` until CodeQL has analyzed the change, and while it adds an error-level alert or a
security alert rated high or critical. Dismiss a false positive on GitHub with a reason. Remove
the ruleset before making the repository private, or it blocks every merge.

The workflow runs `security-and-quality` for every configured language. The
[Python queries](.github/codeql) also flag functions above 15 cognitive complexity
points and nontrivial strings used at least three times in one file. Both report
errors so the existing CodeQL rule blocks new alerts on pull requests. Review
existing alerts separately. Keep default setup off while this workflow uploads
analysis results.

## Private policy

Keep approved fingerprints outside every checkout in a mode-0600 file at
`~/.config/disclosure/private-fingerprints.json`. Use
`python3 scripts/setup-local-security.py --fingerprints /absolute/path/to/approved.json`
to import an existing set and run the full preflight. The helper refuses to replace a
different installed set. Use `--from-approved-identifiers` for hidden interactive input.
To generate a separate file use
`python3 scripts/generate_disclosure_fingerprints.py INPUT OUTPUT`. Each line is
one approved identifier. Use `--token-line N` only for explicitly approved aliases.
The default matches normalized substrings, including across punctuation. Digests of
short names are guessable and must remain private.

Local scans and the installed hook use the private file when present. A public-only
result is insufficient for publication. Review findings privately against their
original context. Never relax a rule simply to pass. Review binary contents and
metadata before approving an exact path and SHA-256. The scanner does not perform OCR.
Submit any policy approval separately from content that depends on it.

## Hosting requirements

These are deployment requirements. Verify settings on GitHub before relying on them.

1. Protect main against deletion and force pushes. Require up-to-date PRs, resolved
   conversations, code-owner review and linear history. Protect release tags and
   configure read-only default workflow permissions. Allow only GitHub-owned actions
   and require full commit SHAs. Restrict any credentialed
   automation to reviewed, trusted inputs. Keep secret scanning, push protection
   and Dependabot alerts enabled where eligible.
2. Restrict the `disclosure-scan` environment to the main branch only. Store
   `DISCLOSURE_PRIVATE_FINGERPRINTS` at environment scope only. Do not copy the
   value to repository secrets, forks, PR jobs, artifacts or logs.
3. [Security](.github/workflows/security.yml) runs without private inputs on PRs,
   merge groups, branches and tags. [Trusted disclosure](.github/workflows/trusted-disclosure.yml)
   uses the default branch's policy in a separate job for same-repository pushes,
   merge groups and dispatches. It fetches the candidate SHA into a bare repository
   as data, reruns the secret scanner and evaluates private fingerprints. Never
   checkout, import or execute candidate code in that job. A missing secret blocks it.
   A new repository needs its own verified numeric repository ID in the workflow.
4. Require Tests, Workflow Skills, Skill Quality Gate, Secret scan, Disclosure scanner tests and
   Trusted institutional data. Require CodeQL results on `main` with a code scanning
   rule. Verify the status producer and exact SHA, including the associated trusted run. For fork contributions, review and import the
   proposed commit to a same-repository branch before private checks. Never send
   private inputs to a fork. Require the tag's own successful Security and trusted
   runs, plus Verify Release, before publishing.
5. [Merge Dependabot updates](.github/workflows/merge-dependabot.yml) merges Dependabot pull
   requests without a review once every check passes, including checks the rules don't require.
   Dependabot must have written every commit and GitHub signed it. `CODEOWNERS` leaves the workflow
   files and CI tool versions unowned for this. A daily run fails, and GitHub emails the owner,
   when one cannot merge. Restore those owners before giving anyone else write access.
6. Review the actual GitHub surface separately. Include every remote ref, retained
   PR data, cached diffs, Actions history, artifacts, wiki, releases and external
   copies. Clean local scans alone cannot authorize a visibility change.
