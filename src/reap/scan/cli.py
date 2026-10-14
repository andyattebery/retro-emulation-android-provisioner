"""reap-scan, the maintainer command (docs/topics/scanning.md#running-it)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Callable, NoReturn, TextIO

from reap import appdata
from reap.errors import ConfigError, ReapError, ScanError
from reap.scan.apps import SCANNERS
from reap.scan.compare import Report, compare, reproduce
from reap.scan.gitcache import GitCache
from reap.scan.release import tag_release
from reap.workspace import Workspace

_SHOWN = 40  # diff lines shown when a reviewed scan doesn't reproduce its stored scan


class _Parser(argparse.ArgumentParser):
    """A usage error exits 1, like every other failure."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(1, f"reap-scan: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="reap-scan", description="Keep reap's facts about apps current. For maintainers.")
    parser.add_argument("--workspace", type=Path, default=None, help="where var/sources/ is kept (default: current directory)")
    parser.add_argument("--repo", type=Path, default=None, help="the reap source checkout to write into (default: found from the current folder)")
    parts = parser.add_subparsers(dest="part", metavar="PART")
    apps = parts.add_parser("apps", help="scan apps' source")
    actions = apps.add_subparsers(dest="action", metavar="ACTION")
    scan = actions.add_parser("scan", help="scan the newest release of each app, or the reviewed commit")
    scan.add_argument("apps", nargs="*", metavar="APP", help="apps to scan (default: every app with a scanner)")
    scan.add_argument("--reviewed", action="store_true", help="scan the reviewed commit, which must reproduce the stored scan")
    accept = actions.add_parser("accept", help="store the newest scan and record it as reviewed")
    accept.add_argument("app", metavar="APP")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    out: TextIO | None = None,
    err: TextIO | None = None,
    cache: Any = None,
    scanners: dict[str, Any] | None = None,
    data: Path | None = None,
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.part != "apps" or args.action is None:
        parser.print_help(out)
        return 1
    scanners = SCANNERS if scanners is None else scanners
    workspace = Workspace((args.workspace or Path.cwd()).resolve())
    cache = cache or GitCache(workspace.var / "sources")
    try:
        apps_dir = (Path(data) if data else _checkout_data(args.repo or Path.cwd())) / "apps"
        if args.action == "accept":
            return _accept(args.app, scanners, cache, apps_dir, out, err)
        return _scan(args.apps or sorted(scanners), args.reviewed, scanners, cache, apps_dir, out)
    except ReapError as exc:
        print(f"reap-scan: error: {exc}", file=err)
        return 1


def _checkout_data(start: Path) -> Path:
    """src/reap/data in the reap source checkout at or above `start`. reap-scan writes into the repository,
    never into an installed package."""
    for folder in [start.resolve(), *start.resolve().parents]:
        pyproject = folder / "pyproject.toml"
        if pyproject.is_file() and 'name = "reap"' in pyproject.read_text(encoding="utf-8") and (folder / "src" / "reap" / "data").is_dir():
            return folder / "src" / "reap" / "data"
    raise ScanError(f"no reap source checkout at or above {start}; run reap-scan in one, or pass --repo")


def _scanner(scanners: dict[str, Any], name: str) -> Any:
    if name not in scanners:
        raise ScanError(f"unknown app {name}; scanners exist for: {', '.join(sorted(scanners))}")
    return scanners[name]


def _reader(cache: Any, url: str, commit: str) -> Callable[[str], str]:
    read_already: dict[str, str] = {}

    def read(path: str) -> str:
        if path not in read_already:
            text = cache.read(url, commit, path)
            if text is None:
                raise ScanError(f"{path} isn't in {url} at {commit[:7]}")
            read_already[path] = text
        return read_already[path]

    return read


def _run_scanner(name: str, scanner: Any, cache: Any, commit: str) -> appdata.Scan:
    """The scanner's result. A value outside the schema is the scanner's bug, so it's reported as a scanner problem."""
    try:
        return scanner.scan(_reader(cache, scanner.SOURCE, commit))
    except ValueError as exc:
        raise ScanError(f"{name}'s scanner built a value outside the schema: {exc}") from exc


def _scan(names: list[str], reviewed: bool, scanners: dict[str, Any], cache: Any, apps_dir: Path, out: TextIO) -> int:
    failed = False
    for name in names:
        scanner = _scanner(scanners, name)
        stored = appdata.load_stored(apps_dir, name)
        mapping = appdata.load_mapping(apps_dir, name)
        if reviewed:
            failed |= _scan_reviewed(name, scanner, cache, stored, mapping, out)
            continue
        try:
            release = scanner.newest(cache)
            commit = cache.fetch(scanner.SOURCE, release.ref, release.commit)
        except ScanError as exc:
            print(f"{name}: couldn't fetch its source: {exc}", file=out)
            failed = True
            continue
        try:
            scan = _run_scanner(name, scanner, cache, commit)
        except ScanError as exc:
            report = Report(name, release.name, commit, stored.source.release if stored else None)
            report.problems.append(str(exc))
        else:
            report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set())
        print(report.render(), file=out)
        failed |= report.failed
    return 1 if failed else 0


def _scan_reviewed(name: str, scanner: Any, cache: Any, stored: Any, mapping: Any, out: TextIO) -> bool:
    """True when the reviewed commit's scan doesn't reproduce the stored scan, or can't be made."""
    if stored is None or mapping is None or mapping.reviewed is None:
        print(f"{name}: nothing reviewed yet; run `reap-scan apps accept {name}` first", file=out)
        return True
    if stored.source.commit != mapping.reviewed.commit:
        print(f"{name}: the stored scan is from {stored.source.commit[:7]}, but the mapping reviewed {mapping.reviewed.commit[:7]}", file=out)
        return True
    release = tag_release(cache, scanner.SOURCE, mapping.reviewed.release)
    if release.commit != mapping.reviewed.commit:
        print(f"{name}: tag {release.name} now points at {release.commit[:7]}, not the reviewed {mapping.reviewed.commit[:7]}", file=out)
        return True
    commit = cache.fetch(scanner.SOURCE, release.ref, release.commit)
    diff = reproduce(stored, _run_scanner(name, scanner, cache, commit))
    if not diff:
        print(f"{name} {release.name}: reproduces the stored scan", file=out)
        return False
    print(f"{name} {release.name}: the scan doesn't reproduce the stored scan, so the scanner or the stored scan has changed:", file=out)
    for line in diff[:_SHOWN]:
        print(f"  {line}", file=out)
    if len(diff) > _SHOWN:
        print(f"  ... and {len(diff) - _SHOWN} more lines", file=out)
    return True


def _accept(name: str, scanners: dict[str, Any], cache: Any, apps_dir: Path, out: TextIO, err: TextIO) -> int:
    scanner = _scanner(scanners, name)
    try:
        stored = appdata.load_stored(apps_dir, name)
    except ConfigError as exc:
        # load_stored's message says to accept again, so accepting can't stop on it.
        print(f"{name}: the stored scan can't be read, so it's replaced as if there were none: {exc}", file=err)
        stored = None
    mapping = appdata.load_mapping(apps_dir, name)
    uses = mapping.uses() if mapping else set()
    release = scanner.newest(cache)
    commit = cache.fetch(scanner.SOURCE, release.ref, release.commit)
    scan = _run_scanner(name, scanner, cache, commit)
    report = compare(name, release.name, commit, stored, scan, uses)
    if stored is None:
        # compare finds Broken among the stored scan's keys. With none, a used key the new scan lacks is Broken.
        lacking = uses - {(key.file, key.key) for key in scan.facts.keys}
        report.broken += [f"{appdata.key_item(file, key)} (not in {release.name}): a mapping uses it" for file, key in sorted(lacking)]
    if report.failed:
        print(report.render(), file=out)
        print(f"{name}: not accepted while anything is Broken", file=out)
        return 1
    # save_reviewed is the write that can refuse (a `reviewed` not on one line), so it goes first and a
    # refusal leaves both files as they were.
    appdata.save_reviewed(apps_dir, name, appdata.Reviewed(release.name, commit, scan.facts.version))
    appdata.save_stored(apps_dir, appdata.StoredScan(name, appdata.Source(scanner.SOURCE, release.name, commit), scan.facts))
    places = len(scan.facts.places)
    print(f"{name}: accepted {release.name} ({commit[:7]}): {len(scan.facts.keys)} keys in {places} place{'' if places == 1 else 's'}", file=out)
    return 0
