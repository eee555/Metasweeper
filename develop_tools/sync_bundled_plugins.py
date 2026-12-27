#!/usr/bin/env python3
"""Sync bundled plugin submodules into the user plugin directory."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

DEFAULT_TAG_PREFIX = "metasweeper-v"
META_FILENAME = ".metasweeper-plugin.json"
_PUBLIC_HOSTS = {
    "github.com": "github",
    "gitlab.com": "gitlab",
    "gitee.com": "gitee",
    "codeberg.org": "gitea",
}
_VERSION_RE = re.compile(
    r"^\d+(?:\.\d+)*"
    r"(?:[._-]?post[._-]?\d+)?"
    r"(?:\.dev\d+)?"
    r"(?:\+[a-z0-9]+(?:[._-][a-z0-9]+)*)?$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SyncResult:
    source: Path
    destination: Path
    module_name: str
    repository: str
    platform: str
    tag: str
    commit: str
    version: str


def find_plugin_package(root: Path) -> Path:
    """Locate the single plugin package directory containing __init__.py."""
    if (root / "__init__.py").is_file():
        return root
    directories = [
        path for path in root.iterdir()
        if path.is_dir() and path.name != "__MACOSX" and not path.name.startswith(".")
    ]
    packages = [path for path in directories if (path / "__init__.py").is_file()]
    if not packages and len(directories) == 1:
        return find_plugin_package(directories[0])
    if len(packages) != 1:
        raise ValueError(
            f"Expected exactly one plugin package with __init__.py under {root}, "
            f"found {len(packages)}"
        )
    return packages[0]


def _run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _git_output(repo: Path, *args: str, required: bool = True) -> str:
    result = _run_git(repo, *args)
    if result.returncode != 0:
        if required:
            detail = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(f"git {' '.join(args)} failed in {repo}: {detail}")
        return ""
    return result.stdout.strip()


def _remote_to_https(value: str) -> str:
    raw = value.strip()
    if raw.startswith("git@") and ":" in raw:
        host = raw.split("@", 1)[1].split(":", 1)[0]
        path = raw.split(":", 1)[1].lstrip("/")
        return f"https://{host}/{path}"
    if raw.startswith("ssh://"):
        parts = urlsplit(raw)
        host = parts.hostname or ""
        authority = f"{host}:{parts.port}" if parts.port and parts.port != 22 else host
        return f"https://{authority}/{parts.path.lstrip('/')}"
    return raw


def parse_repository_url(value: str) -> tuple[str, str, str]:
    """Return (repository, platform, module_name) matching PluginRepository."""
    raw = _remote_to_https(value)
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower()
    if (
        parts.scheme != "https"
        or not host
        or parts.username
        or parts.password
        or re.search(r"[\s\\]", parts.netloc)
    ):
        raise ValueError(f"Unsupported repository URL: {value}")
    platform = _PUBLIC_HOSTS.get(host)
    if platform is None:
        raise ValueError(f"Unsupported repository host: {host}")
    if parts.port not in (None, 443):
        raise ValueError(f"Unsupported repository port: {parts.port}")

    raw_path = unquote(parts.path).strip("/")
    if platform == "gitlab":
        raw_path = raw_path.split("/-/", 1)[0]
    else:
        raw_path = "/".join(raw_path.split("/")[:2])
    path = raw_path.removesuffix(".git")
    segments = path.split("/")
    if len(segments) < 2 or any(
        segment in ("", ".", "..") or not re.fullmatch(r"[\w.-]+", segment, re.ASCII)
        for segment in segments
    ):
        raise ValueError(f"Unsupported repository URL: {value}")

    repository = f"https://{host}/{path}"
    if host == "codeberg.org":
        prefix = "codeberg"
    elif host in ("github.com", "gitlab.com", "gitee.com"):
        prefix = platform
    else:
        prefix = f"{platform}_{host}"
    module_name = re.sub(r"[^a-z0-9_]", "_", f"{prefix}_{path}".lower())
    return repository, platform, module_name


def parse_tag_version(tag_name: str, tag_prefix: str = DEFAULT_TAG_PREFIX) -> str:
    """Extract a stable numeric version from a tag, or return an empty string."""
    raw = tag_name.strip()
    if not raw:
        return ""
    candidates = [raw]
    if tag_prefix and raw.lower().startswith(tag_prefix.lower()):
        candidate = raw[len(tag_prefix):]
        if candidate:
            candidates.append(candidate)
    for candidate_prefix in ("v", "V"):
        if raw.startswith(candidate_prefix) and len(raw) > 1:
            candidates.append(raw[1:])
    for candidate in candidates:
        candidate = candidate.lstrip("vV")
        if _VERSION_RE.fullmatch(candidate):
            return candidate
    return ""


def _copy_package(package: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_dir() and not destination.is_symlink():
        shutil.rmtree(destination)
    elif destination.exists() or destination.is_symlink():
        destination.unlink()
    shutil.copytree(
        package,
        destination,
        ignore=shutil.ignore_patterns("__pycache__", ".git", "*.pyc"),
    )


def sync_submodule(
    submodule: Path,
    dest_root: Path,
    *,
    tag_prefix: str = DEFAULT_TAG_PREFIX,
) -> SyncResult:
    package = find_plugin_package(submodule)
    remote = _git_output(submodule, "config", "--get", "remote.origin.url")
    repository, platform, module_name = parse_repository_url(remote)
    commit = _git_output(submodule, "rev-parse", "HEAD")
    tag = _git_output(
        submodule, "describe", "--tags", "--exact-match", "HEAD", required=False
    )
    if not tag:
        tag = _git_output(
            submodule, "describe", "--tags", "--abbrev=0", "HEAD", required=False
        )
    version = parse_tag_version(tag, tag_prefix)

    destination = dest_root / module_name
    _copy_package(package, destination)
    metadata = {
        "repository": repository,
        "platform": platform,
        "tag": tag,
        "commit": commit,
    }
    if version:
        metadata["version"] = version
    metadata["tag_prefix"] = tag_prefix
    (destination / META_FILENAME).write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return SyncResult(
        source=package,
        destination=destination,
        module_name=module_name,
        repository=repository,
        platform=platform,
        tag=tag,
        commit=commit,
        version=version,
    )


def _is_uninitialized_submodule(path: Path) -> bool:
    if not any(path.iterdir()):
        return True
    return not (path / ".git").exists()


def has_effective_requirements(path: Path) -> bool:
    """Return whether a requirements file contains anything besides comments/blanks."""
    if not path.is_file():
        return False
    content = path.read_text(encoding="utf-8-sig")
    for raw in content.splitlines():
        line = re.split(r"\s+#", raw, maxsplit=1)[0].strip()
        if line and not line.startswith("#"):
            return True
    return False


def install_synced_dependencies(
    results: Sequence[SyncResult],
    data_dir: Path,
    *,
    repo_root: Path | None = None,
    output: Callable[[str], None] = print,
    index_url: str | None = None,
) -> list[SyncResult]:
    """Install dependencies for synced plugins into the manager's default library dir."""
    pending = [
        (result, result.destination / "requirements.txt")
        for result in results
        if has_effective_requirements(result.destination / "requirements.txt")
    ]
    if not pending:
        return []

    root = repo_root or Path(__file__).resolve().parents[1]
    src_dir = str(root / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from plugin_manager.plugin_lib_env import install_plugin_requirements

    installed: list[SyncResult] = []
    for result, requirements in pending:
        output(f"Installing dependencies for {result.module_name}...")
        install_kwargs: dict[str, object] = {"output_callback": output}
        if index_url is not None:
            install_kwargs["index_url"] = index_url
        error = install_plugin_requirements(
            data_dir,
            requirements,
            **install_kwargs,
        )
        if error:
            raise RuntimeError(
                f"Dependency installation failed for {result.module_name} "
                f"({requirements}): {error}"
            )
        installed.append(result)
        output(f"Dependencies installed for {result.module_name}.")
    return installed


def sync_bundled_plugins(
    source: Path,
    dest: Path,
    *,
    tag_prefix: str = DEFAULT_TAG_PREFIX,
) -> list[SyncResult]:
    results: list[SyncResult] = []
    if not source.is_dir():
        raise FileNotFoundError(f"Bundled plugin directory not found: {source}")
    for entry in sorted(source.iterdir(), key=lambda path: path.name):
        if entry.name.startswith(".") or not entry.is_dir():
            continue
        if _is_uninitialized_submodule(entry):
            continue
        results.append(sync_submodule(entry, dest, tag_prefix=tag_prefix))
    return results


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Sync bundled plugin submodules into user_plugins.",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=repo_root / "bundled_plugins",
        help="Directory containing bundled plugin submodules.",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=repo_root / "user_plugins",
        help="Destination user_plugins directory.",
    )
    parser.add_argument(
        "--install-deps",
        action="store_true",
        default=False,
        help="Install dependencies declared by synced plugins (requires network access).",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=repo_root / "src" / "data",
        metavar="PATH",
        help=(
            "Data directory whose plugin_libs directory receives dependencies "
            "(only used with --install-deps; default: <repo_root>/src/data)."
        ),
    )
    parser.add_argument(
        "--index-url",
        default=None,
        metavar="URL",
        help=(
            "Override the PyPI index URL for this dependency installation "
            "(only used with --install-deps; defaults to plugin manager settings)."
        ),
    )
    args = parser.parse_args(argv)

    source = args.source if args.source.is_absolute() else Path.cwd() / args.source
    dest = args.dest if args.dest.is_absolute() else Path.cwd() / args.dest
    try:
        results = sync_bundled_plugins(source, dest)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for result in results:
        label = result.tag or result.commit[:12]
        version = f" ({result.version})" if result.version else ""
        print(f"Synced {result.module_name}: {label}{version}")
    if not results:
        print("No initialized bundled plugins found.")
    if args.install_deps:
        data_dir = (
            args.data_dir if args.data_dir.is_absolute() else Path.cwd() / args.data_dir
        )
        try:
            install_synced_dependencies(
                results,
                data_dir.resolve(),
                repo_root=repo_root,
                index_url=args.index_url,
            )
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
