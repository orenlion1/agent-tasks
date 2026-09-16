#!/usr/bin/env python3
"""Run tokenless agent-task checks against the reviewed upstream harness.

The runner trusts the local Python, Git, and Node installations selected from PATH. They are
prerequisites, not a privilege boundary. A process already able to replace files owned by the same
OS account is outside this runner's threat model. The boundary enforced here is narrower: caller
credentials and home-directory state do not reach the pinned, freshly cloned harness, and evidence
is private and outside the source checkout.
"""

from __future__ import annotations

import argparse
import datetime as dt
import errno
import fcntl
import hashlib
import os
from pathlib import Path
import select
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from typing import NoReturn, TextIO


REVIEWED_HARNESS_REVISION = "be4e44a9fbc5e8df0beaefadbb28bd22ee61cc39"
REMOTE_HARNESS = "https://github.com/addyosmani/agent-skills.git"
OFFLINE_COMMANDS = (
    # node scripts/validate-skills.js
    ("scripts/validate-skills.js",),
    # node scripts/run-evals.js --min-rank1 80
    ("scripts/run-evals.js", "--min-rank1", "80"),
    # node scripts/run-evals.js --behavioral agent-task --dry-run
    ("scripts/run-evals.js", "--behavioral", "agent-task", "--dry-run"),
)
GENERATED_FIXTURE_STATE = {".gh-shim.log", ".jira-shim.log", ".scm-shim.log"}


class RunnerError(RuntimeError):
    def __init__(self, message: str, *, status: int = 2, stage: str = "preflight"):
        super().__init__(message)
        self.status = status or 2
        self.stage = stage


class SignalExit(RunnerError):
    def __init__(self, signum: int):
        super().__init__(
            f"interrupted by signal {signum}", status=128 + signum, stage="signal"
        )


def fail(message: str, *, status: int = 2, stage: str = "preflight") -> NoReturn:
    raise RunnerError(message, status=status, stage=stage)


def canonical_directory(value: str | Path, label: str) -> Path:
    try:
        path = Path(value).resolve(strict=True)
    except (OSError, RuntimeError) as error:
        fail(f"{label} is not a safe existing directory: {error}")
    if not path.is_dir():
        fail(f"{label} is not a directory: {path}")
    return path


def contains(parent: Path, child: Path) -> bool:
    try:
        child.relative_to(parent)
    except ValueError:
        return False
    return True


def reject_overlap(first: Path, second: Path, message: str) -> None:
    if contains(first, second) or contains(second, first):
        fail(message)


def resolve_tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        fail(f"missing required command: {name}")
    resolved = os.path.realpath(path)
    try:
        details = os.stat(resolved, follow_symlinks=False)
    except OSError as error:
        fail(f"cannot inspect {name}: {error}")
    if not stat.S_ISREG(details.st_mode) or not details.st_mode & 0o111:
        fail(f"{name} did not resolve to an executable regular file")
    return resolved


def make_environment(workspace: Path, tools: tuple[str, ...]) -> dict[str, str]:
    directories: dict[str, str] = {}
    for name in ("home", "state", "config", "cache", "tmp"):
        path = workspace / name
        path.mkdir(mode=0o700)
        directories[name] = str(path)

    path_entries: list[str] = []
    for tool in tools:
        parent = str(Path(tool).parent)
        if parent not in path_entries:
            path_entries.append(parent)
    for fallback in ("/usr/bin", "/bin"):
        if fallback not in path_entries:
            path_entries.append(fallback)

    return {
        "HOME": directories["home"],
        "XDG_STATE_HOME": directories["state"],
        "XDG_CONFIG_HOME": directories["config"],
        "XDG_CACHE_HOME": directories["cache"],
        "TMPDIR": directories["tmp"],
        "PATH": os.pathsep.join(path_entries),
        "LC_ALL": "C",
        "LANG": "C",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    }


_active_child: subprocess.Popen[str] | None = None


def signal_process_group(process_group: int, signum: int) -> None:
    try:
        os.killpg(process_group, signum)
    except ProcessLookupError:
        pass
    except PermissionError:
        # Darwin reports EPERM when an anchored group contains only its zombie leader. Any live
        # same-user descendant makes the group signalable and is handled by the call above.
        if sys.platform != "darwin":
            raise


def _handle_signal(signum: int, _frame: object) -> NoReturn:
    child = _active_child
    if child is not None and child.returncode is None:
        signal_process_group(child.pid, signum)
        # Leave the group leader unreaped during the grace period so its PID/PGID cannot be
        # recycled before the group-wide escalation.
        time.sleep(1)
        signal_process_group(child.pid, signal.SIGKILL)
        child.wait()
    raise SignalExit(signum)


def install_signal_handlers() -> None:
    for signum in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM):
        signal.signal(signum, _handle_signal)


def command_text(command: list[str]) -> str:
    return " ".join(command)


def normalized_returncode(returncode: int) -> int:
    return 128 - returncode if returncode < 0 else returncode


def can_wait_without_reaping() -> bool:
    return (
        callable(getattr(os, "waitid", None))
        and all(hasattr(os, name) for name in ("P_PID", "WEXITED", "WNOWAIT"))
    ) or (
        sys.platform == "darwin"
        and all(
            hasattr(select, name)
            for name in (
                "kqueue",
                "kevent",
                "KQ_FILTER_PROC",
                "KQ_EV_ADD",
                "KQ_EV_ENABLE",
                "KQ_EV_ONESHOT",
                "KQ_EV_ERROR",
                "KQ_NOTE_EXIT",
            )
        )
    )


def wait_without_reaping(pid: int) -> None:
    if callable(getattr(os, "waitid", None)):
        os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)
        return

    queue = select.kqueue()
    try:
        change = select.kevent(
            pid,
            filter=select.KQ_FILTER_PROC,
            flags=select.KQ_EV_ADD | select.KQ_EV_ENABLE | select.KQ_EV_ONESHOT,
            fflags=select.KQ_NOTE_EXIT,
        )
        events = queue.control([change], 1, None)
    finally:
        queue.close()
    event = events[0]
    if event.flags & select.KQ_EV_ERROR:
        # Registering after a fast child exit returns ESRCH on Darwin. The direct child is still
        # waitable and unreaped, so its PID remains reserved and the cleanup invariant still holds.
        if event.data == errno.ESRCH:
            return
        raise OSError(event.data, os.strerror(event.data))


def run_command(
    command: list[str],
    *,
    environment: dict[str, str],
    stage: str,
    cwd: Path | None = None,
    log: TextIO | None = None,
) -> subprocess.CompletedProcess[str]:
    global _active_child
    if log is not None:
        log.write(f"$ {command_text(command)}\n")
        log.flush()
    if not can_wait_without_reaping():
        fail("Python runtime cannot wait for a child without reaping it", stage=stage)
    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as captured:
        try:
            child = subprocess.Popen(
                command,
                cwd=cwd,
                env=environment,
                stdout=captured,
                stderr=subprocess.STDOUT,
                text=True,
                start_new_session=True,
            )
        except OSError as error:
            fail(f"could not launch {command[0]}: {error}", stage=stage)
        _active_child = child
        try:
            wait_without_reaping(child.pid)
            # The exited, unreaped group leader keeps its PID/PGID reserved while any unexpected
            # descendants are removed. Reap only after the group-wide cleanup.
            signal_process_group(child.pid, signal.SIGKILL)
            child.wait()
        finally:
            _active_child = None
        captured.seek(0)
        stdout = captured.read()
    if stdout:
        if log is not None:
            log.write(stdout)
            if not stdout.endswith("\n"):
                log.write("\n")
            log.flush()
    return subprocess.CompletedProcess(
        command, normalized_returncode(child.returncode), stdout, ""
    )


def checked_output(
    command: list[str],
    *,
    environment: dict[str, str],
    stage: str,
    cwd: Path | None = None,
    log: TextIO | None = None,
) -> str:
    result = run_command(command, environment=environment, stage=stage, cwd=cwd, log=log)
    if result.returncode != 0:
        fail(
            f"command failed with exit {result.returncode}: {command_text(command)}",
            status=result.returncode,
            stage=stage,
        )
    return result.stdout.strip()


class Evidence:
    def __init__(self, output_root: Path):
        before = output_root.stat()
        self.output_fd = os.open(
            output_root,
            os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
        )
        after = os.fstat(self.output_fd)
        if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
            os.close(self.output_fd)
            fail("output root changed while it was opened", stage="evidence")

        run_date = dt.date.today().isoformat()
        for number in range(1, 10_000):
            name = f"{run_date}-run-{number}"
            try:
                os.mkdir(name, mode=0o700, dir_fd=self.output_fd)
            except FileExistsError:
                continue
            self.name = name
            self._path_hint = output_root / name
            self.run_fd = os.open(
                name,
                os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
                dir_fd=self.output_fd,
            )
            os.fchmod(self.run_fd, 0o700)
            break
        else:
            os.close(self.output_fd)
            fail("could not allocate a new evidence directory", stage="evidence")

        raw_fd = os.open(
            "run.log",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW,
            0o600,
            dir_fd=self.run_fd,
        )
        os.fchmod(raw_fd, 0o600)
        self.log = os.fdopen(raw_fd, "w", encoding="utf-8")

    @property
    def path(self) -> Path:
        candidates: list[Path] = []
        proc_path = Path(f"/proc/self/fd/{self.run_fd}")
        try:
            candidates.append(Path(os.readlink(proc_path)))
        except OSError:
            pass

        get_path = getattr(fcntl, "F_GETPATH", None)
        if get_path is not None:
            try:
                raw = fcntl.fcntl(self.run_fd, get_path, b"\0" * 1024)
                current = raw.split(b"\0", 1)[0]
                if current:
                    candidates.append(Path(os.fsdecode(current)))
            except OSError:
                pass

        candidates.append(self._path_hint)
        opened = os.fstat(self.run_fd)
        for candidate in candidates:
            try:
                current = candidate.stat()
            except OSError:
                continue
            if (current.st_dev, current.st_ino) == (opened.st_dev, opened.st_ino):
                return candidate
        fail("could not resolve the descriptor-bound evidence path", stage="evidence")

    def finish(
        self,
        *,
        status: str,
        stage: str,
        exit_code: int,
        repository_revision: str,
        harness_revision: str,
        source_manifest_initial: str,
        source_manifest_final: str,
        error: str | None,
    ) -> None:
        self.log.flush()
        provenance_fd = os.open(
            "provenance.log",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW,
            0o600,
            dir_fd=self.run_fd,
        )
        os.fchmod(provenance_fd, 0o600)
        with os.fdopen(provenance_fd, "w", encoding="utf-8") as provenance:
            provenance.write(f"status: {status}\n")
            provenance.write(f"stage: {stage}\n")
            provenance.write(f"exit_code: {exit_code}\n")
            provenance.write(f"repository_revision: {repository_revision}\n")
            provenance.write(f"harness_revision: {harness_revision}\n")
            provenance.write(f"source_manifest_initial: {source_manifest_initial}\n")
            provenance.write(f"source_manifest_final: {source_manifest_final}\n")
            provenance.write(f"reviewed_harness_revision: {REVIEWED_HARNESS_REVISION}\n")
            provenance.write("mode: deterministic\n")
            if error:
                provenance.write(f"error: {error}\n")

    def close(self) -> None:
        self.log.close()
        os.close(self.run_fd)
        os.close(self.output_fd)


def reject_symlinks(root: Path, label: str) -> None:
    if root.is_symlink():
        fail(f"{label} must not be a symbolic link", stage="staging")
    if not root.is_dir():
        fail(f"{label} must be a directory", stage="staging")
    for current, directory_names, file_names in os.walk(root, followlinks=False):
        current_path = Path(current)
        for name in directory_names + file_names:
            path = current_path / name
            details = path.lstat()
            if stat.S_ISLNK(details.st_mode):
                fail(f"source tree contains a symbolic link: {path}", stage="staging")
            if not (stat.S_ISDIR(details.st_mode) or stat.S_ISREG(details.st_mode)):
                fail(f"source tree contains a non-regular entry: {path}", stage="staging")
            if name in GENERATED_FIXTURE_STATE:
                fail(f"generated fixture state must be removed: {path}", stage="staging")


def require_directory(path: Path, label: str) -> None:
    if path.is_symlink():
        fail(f"{label} must not be a symbolic link", stage="staging")
    if not path.is_dir():
        fail(f"{label} is missing", stage="staging")


def copy_directory(source: Path, target: Path, label: str) -> None:
    reject_symlinks(source, label)
    if target.exists() or target.is_symlink():
        fail(f"staging destination already exists: {target}", stage="staging")
    shutil.copytree(source, target, symlinks=False)


def source_manifest(skill_source: Path, evals_source: Path) -> str:
    """Hash the exact repository inputs staged or executed by this runner."""
    digest = hashlib.sha256()

    def frame(value: bytes) -> None:
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)

    roots = [
        skill_source / "SKILL.md",
        *(skill_source / name for name in ("references", "assets", "scripts", "agents")),
        evals_source / "cases" / "agent-task.json",
        evals_source / "fixtures" / "agent-task",
        *(evals_source / name for name in ("run-local.py", "run-local.sh", "run-harness.sh")),
    ]
    paths: list[Path] = []
    for root in roots:
        if root.is_dir() and not root.is_symlink():
            paths.append(root)
            for current, directory_names, file_names in os.walk(root, followlinks=False):
                directory_names.sort()
                file_names.sort()
                current_path = Path(current)
                paths.extend(current_path / name for name in directory_names + file_names)
        else:
            paths.append(root)

    for path in sorted(set(paths), key=lambda item: item.relative_to(skill_source).as_posix()):
        try:
            details = path.lstat()
        except OSError as error:
            fail(f"cannot inspect source manifest entry {path}: {error}", stage="source")
        relative = path.relative_to(skill_source).as_posix().encode()
        frame(relative)
        frame(f"{stat.S_IMODE(details.st_mode):o}".encode())
        if stat.S_ISDIR(details.st_mode):
            frame(b"directory")
        elif stat.S_ISREG(details.st_mode):
            frame(b"file")
            try:
                frame(path.read_bytes())
            except OSError as error:
                fail(f"cannot read source manifest entry {path}: {error}", stage="source")
        else:
            fail(f"source manifest contains an unsafe entry: {path}", stage="source")
    return digest.hexdigest()


def validate_harness(
    harness: Path,
    expected_revision: str,
    *,
    git: str,
    environment: dict[str, str],
    log: TextIO | None,
) -> str:
    if expected_revision != REVIEWED_HARNESS_REVISION:
        fail("expected harness revision is not the reviewed upstream pin", stage="revision")
    revision = checked_output(
        [git, "-C", str(harness), "rev-parse", "HEAD"],
        environment=environment,
        stage="revision",
        log=log,
    )
    if revision != REVIEWED_HARNESS_REVISION:
        fail("harness revision does not match the reviewed upstream pin", stage="revision")
    status = checked_output(
        [
            git,
            "-C",
            str(harness),
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.untrackedCache=false",
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--ignored=matching",
        ],
        environment=environment,
        stage="status",
        log=log,
    )
    if status:
        fail("harness must be pristine at the reviewed upstream pin", stage="status")
    return revision


def verify_upstream_scripts(
    harness: Path,
    *,
    git: str,
    environment: dict[str, str],
    log: TextIO | None,
) -> None:
    revision = checked_output(
        [git, "-C", str(harness), "rev-parse", "HEAD"],
        environment=environment,
        stage="execution",
        log=log,
    )
    if revision != REVIEWED_HARNESS_REVISION:
        fail("harness revision changed before execution", stage="execution")
    status = checked_output(
        [
            git,
            "-C",
            str(harness),
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.untrackedCache=false",
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--ignored=matching",
            "--",
            "scripts",
        ],
        environment=environment,
        stage="execution",
        log=log,
    )
    if status:
        fail("harness scripts changed before execution", stage="execution")


def stage_agent_task(harness: Path, skill_source: Path, evals_source: Path) -> None:
    reject_overlap(harness, skill_source, "harness and source skill overlap")
    reject_overlap(harness, evals_source, "harness and source evals overlap")

    for path, label in (
        (harness / "scripts", "scripts"),
        (harness / "skills", "skills"),
        (harness / "evals" / "cases", "evals/cases"),
        (harness / "evals" / "fixtures", "evals/fixtures"),
    ):
        require_directory(path, label)
    for path in (
        harness / "scripts" / "validate-skills.js",
        harness / "scripts" / "run-evals.js",
    ):
        if path.is_symlink() or not path.is_file():
            fail(f"required harness entry point is unsafe: {path}", stage="staging")

    skill_file = skill_source / "SKILL.md"
    if skill_file.is_symlink() or not skill_file.is_file():
        fail("source SKILL.md is unsafe", stage="staging")
    for name in ("references", "assets", "scripts", "agents"):
        reject_symlinks(skill_source / name, f"source {name}")
    source_cases = evals_source / "cases" / "agent-task.json"
    if source_cases.is_symlink() or not source_cases.is_file():
        fail("source eval case file is unsafe", stage="staging")
    source_fixtures = evals_source / "fixtures" / "agent-task"
    reject_symlinks(source_fixtures, "source eval fixtures")

    target_skill = harness / "skills" / "agent-task"
    if target_skill.exists() or target_skill.is_symlink():
        fail("skills/agent-task already exists", stage="staging")
    target_skill.mkdir(mode=0o700)
    shutil.copy2(skill_file, target_skill / "SKILL.md", follow_symlinks=False)
    for name in ("references", "assets", "scripts", "agents"):
        copy_directory(skill_source / name, target_skill / name, f"source {name}")

    target_cases = harness / "evals" / "cases" / "agent-task.json"
    if target_cases.exists() or target_cases.is_symlink():
        fail("evals/cases/agent-task.json already exists", stage="staging")
    shutil.copy2(source_cases, target_cases, follow_symlinks=False)

    target_fixtures = harness / "evals" / "fixtures" / "agent-task"
    copy_directory(source_fixtures, target_fixtures, "source eval fixtures")
    for fixture in sorted(target_fixtures.iterdir()):
        if fixture.name.startswith("."):
            continue
        if not fixture.is_dir() or fixture.is_symlink():
            fail(f"staged fixture is unsafe: {fixture}", stage="staging")
        fixture_skill = fixture / "skill"
        fixture_skill.mkdir(mode=0o700)
        for name in ("references", "assets"):
            copy_directory(skill_source / name, fixture_skill / name, f"source {name}")


def run_harness(
    harness: Path,
    expected_revision: str,
    skill_source: Path,
    evals_source: Path,
    *,
    git: str,
    node: str,
    environment: dict[str, str],
    log: TextIO | None,
) -> None:
    validate_harness(
        harness,
        expected_revision,
        git=git,
        environment=environment,
        log=log,
    )
    stage_agent_task(harness, skill_source, evals_source)
    for arguments in OFFLINE_COMMANDS:
        verify_upstream_scripts(harness, git=git, environment=environment, log=log)
        result = run_command(
            [node, *arguments],
            environment=environment,
            stage="execution",
            cwd=harness,
            log=log,
        )
        if result.returncode != 0:
            fail(
                f"deterministic tier failed with exit {result.returncode}: {' '.join(arguments)}",
                status=result.returncode,
                stage="execution",
            )
    verify_upstream_scripts(harness, git=git, environment=environment, log=log)


def internal_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run-harness.sh",
        description="stage and run the three deterministic offline tiers",
    )
    parser.add_argument("harness")
    parser.add_argument("revision")
    parser.add_argument("skill_source")
    parser.add_argument("evals_source")
    return parser


def run_internal(arguments: list[str]) -> int:
    options = internal_parser().parse_args(arguments)
    harness = canonical_directory(options.harness, "harness clone")
    skill_source = canonical_directory(options.skill_source, "source skill")
    evals_source = canonical_directory(options.evals_source, "source evals")
    git = resolve_tool("git")
    node = resolve_tool("node")
    with tempfile.TemporaryDirectory(prefix="agent-task-harness.", dir="/tmp") as temporary:
        workspace = Path(temporary)
        environment = make_environment(workspace, (git, node, sys.executable))
        run_harness(
            harness,
            options.revision,
            skill_source,
            evals_source,
            git=git,
            node=node,
            environment=environment,
            log=sys.stdout,
        )
    return 0


def public_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="run-local.sh")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--harness")
    parser.add_argument("--output-root", required=True)
    return parser


def run_public(arguments: list[str]) -> int:
    options = public_parser().parse_args(arguments)
    script_path = Path(__file__).resolve(strict=True)
    evals_source = script_path.parent
    skill_source = evals_source.parent

    git = resolve_tool("git")
    node = resolve_tool("node")
    repo_environment = {
        "PATH": os.pathsep.join((str(Path(git).parent), "/usr/bin", "/bin")),
        "LC_ALL": "C",
        "LANG": "C",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    }
    repo_root_text = checked_output(
        [git, "-C", str(evals_source), "rev-parse", "--show-toplevel"],
        environment=repo_environment,
        stage="preflight",
    )
    repo_root = canonical_directory(repo_root_text, "repository root")
    output_root = canonical_directory(options.output_root, "output root")
    if output_root == Path("/"):
        fail("output root must not be filesystem root")
    reject_overlap(
        output_root,
        repo_root,
        "output root must not be the repository, its descendant, or its ancestor",
    )
    if not os.access(output_root, os.W_OK):
        fail(f"output root is not writable: {output_root}")

    harness_source: str | Path
    if options.harness:
        local_harness = canonical_directory(options.harness, "harness path")
        reject_overlap(
            local_harness,
            repo_root,
            "harness path must not overlap the source repository",
        )
        reject_overlap(
            local_harness,
            output_root,
            "output root must not overlap the local harness source",
        )
        harness_source = local_harness
    else:
        harness_source = REMOTE_HARNESS

    evidence = None if options.check else Evidence(output_root)
    repository_revision = "unavailable"
    harness_revision = "unavailable"
    source_manifest_initial = "unavailable"
    source_manifest_final = "unavailable"
    stage = "bootstrap"
    error: str | None = None
    exit_code = 2
    try:
        with tempfile.TemporaryDirectory(prefix="agent-task-eval.", dir="/tmp") as temporary:
            workspace = Path(temporary)
            environment = make_environment(workspace, (git, node, sys.executable))
            log = evidence.log if evidence else None
            source_manifest_initial = source_manifest(skill_source, evals_source)
            repository_revision = checked_output(
                [git, "-C", str(repo_root), "rev-parse", "HEAD"],
                environment=environment,
                stage="repository",
                log=log,
            )
            node_version = checked_output(
                [node, "--version"],
                environment=environment,
                stage="preflight",
                log=log,
            )
            harness = workspace / "harness"
            clone = run_command(
                [git, "clone", "--quiet", str(harness_source), str(harness)],
                environment=environment,
                stage="clone",
                log=log,
            )
            if clone.returncode != 0:
                fail(
                    f"could not clone the harness source (exit {clone.returncode})",
                    status=clone.returncode,
                    stage="clone",
                )
            checkout = run_command(
                [
                    git,
                    "-C",
                    str(harness),
                    "checkout",
                    "--quiet",
                    "--detach",
                    REVIEWED_HARNESS_REVISION,
                ],
                environment=environment,
                stage="checkout",
                log=log,
            )
            if checkout.returncode != 0:
                fail(
                    f"could not check out the reviewed harness revision (exit {checkout.returncode})",
                    status=checkout.returncode,
                    stage="checkout",
                )
            harness_revision = validate_harness(
                harness,
                REVIEWED_HARNESS_REVISION,
                git=git,
                environment=environment,
                log=log,
            )

            print("Git checkout: ready")
            print(f"Node.js: {node_version}")
            print(f"Python: {sys.version.split()[0]}")
            print(f"Harness source: {harness_source}")
            print("Evaluation mode: deterministic only")
            if options.check:
                print("Preflight complete; no authentication or external model call was made.")
            else:
                stage = "execution"
                run_harness(
                    harness,
                    harness_revision,
                    skill_source,
                    evals_source,
                    git=git,
                    node=node,
                    environment=environment,
                    log=evidence.log,
                )
            exit_code = 0
            stage = "complete"
    except RunnerError as caught:
        error = str(caught)
        exit_code = caught.status
        stage = caught.stage
    except Exception as caught:  # defensive archive for unexpected bootstrap failures
        error = f"unexpected runner failure: {caught}"
        exit_code = 2
        stage = "internal"

    if source_manifest_initial != "unavailable":
        try:
            source_manifest_final = source_manifest(skill_source, evals_source)
            if source_manifest_final != source_manifest_initial:
                fail("source inputs changed during evaluation", stage="source")
        except RunnerError as caught:
            error = str(caught)
            exit_code = caught.status
            stage = caught.stage
        except OSError as caught:
            error = f"could not finalize source manifest: {caught}"
            exit_code = 2
            stage = "source"

    if evidence is None:
        if error:
            print(f"error: {error}", file=sys.stderr)
        return exit_code

    try:
        if error:
            evidence.log.write(f"error: {error}\n")
        evidence.finish(
            status="passed" if exit_code == 0 else "failed",
            stage=stage,
            exit_code=exit_code,
            repository_revision=repository_revision,
            harness_revision=harness_revision,
            source_manifest_initial=source_manifest_initial,
            source_manifest_final=source_manifest_final,
            error=error,
        )
        print(f"Evidence: {evidence.path}")
    finally:
        evidence.close()

    if exit_code != 0:
        print(
            f"Deterministic evaluation failed; evidence was preserved: {error}",
            file=sys.stderr,
        )
    else:
        print("Deterministic evaluation passed. Review the archived evidence before recording it.")
    return exit_code


def main() -> int:
    install_signal_handlers()
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "--internal-harness":
            return run_internal(sys.argv[2:])
        return run_public(sys.argv[1:])
    except RunnerError as error:
        print(f"error: {error}", file=sys.stderr)
        return error.status


if __name__ == "__main__":
    raise SystemExit(main())
