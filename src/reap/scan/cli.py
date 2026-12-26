"""reap-scan, the maintainer command (docs/topics/scanning.md#running-it)."""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any, Callable, NoReturn, TextIO

import yaml

from reap import appdata
from reap.device.adb import Adb
from reap.errors import ApkError, ConfigError, ReapError, ScanError
from reap.net import Http
from reap.scan import cores, folders, models, shaderpack
from reap.scan.apps import SCANNERS
from reap.scan.apps.native import read_natives
from reap.scan.builtcore import BuiltCores, Checked, check
from reap.scan.compare import Report, _count, compare, reproduce
from reap.scan.coreoptions import OptionsReading
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, tag_release
from reap.scan.tree import GitTree
from reap.workspace import Workspace

NOT_READ = "Its options aren't read: its Spec doesn't say where they are."
_SHOWN = 40  # diff lines shown when a reviewed scan doesn't reproduce its stored scan


class _Parser(argparse.ArgumentParser):
    """A usage error exits 1, like every other failure."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(1, f"reap-scan: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="reap-scan", description="Keep reap's facts about apps, cores, models and systems' folders current. For maintainers.")
    parser.add_argument("--workspace", type=Path, default=None, help="where var/sources/ and var/probes/ are kept (default: current directory)")
    parser.add_argument("--repo", type=Path, default=None, help="the reap source checkout to write into (default: found from the current folder)")
    parts = parser.add_subparsers(dest="part", metavar="PART")
    apps = parts.add_parser("apps", help="scan apps' source")
    actions = apps.add_subparsers(dest="action", metavar="ACTION")
    scan = actions.add_parser("scan", help="scan the newest release of each app, or the reviewed commit")
    scan.add_argument("apps", nargs="*", metavar="APP", help="apps to scan (default: every app with a scanner)")
    scan.add_argument("--reviewed", action="store_true", help="scan the reviewed commit, which must reproduce the stored scan")
    accept = actions.add_parser("accept", help="store the newest scan and record it as reviewed")
    accept.add_argument("app", metavar="APP")
    core_part = parts.add_parser("cores", help="read RetroArch cores' names, frame sizes and options from their source")
    core_actions = core_part.add_subparsers(dest="action", metavar="ACTION")
    scan_cores = core_actions.add_parser("scan", help="read the head of each core's branch and report against its stored facts")
    scan_cores.add_argument("cores", nargs="*", metavar="CORE", help="cores to scan (default: every core with a Spec)")
    accept_core = core_actions.add_parser("accept", help="store the facts read at the head of the core's branch in data/cores/")
    accept_core.add_argument("core", metavar="CORE")
    model_part = parts.add_parser("models", help="probe a model's controller and screens on a device you hold")
    model_actions = model_part.add_subparsers(dest="action", metavar="ACTION")
    probe = model_actions.add_parser("probe", help="read the connected device's screens, and probe its controller one press at a time")
    probe.add_argument("-d", "--device", help="the ADB connection id, when more than one device is connected")
    probe.add_argument("--slots", help="press only these slots, comma-separated (l2,r2); the rest come from today's session or the stored facts")
    probe.add_argument("--screen", action="store_true", help="read only the screens, with nothing to press; the controller's facts come from today's session or the stored facts")
    accept_model = model_actions.add_parser("accept", help="store the latest probe session's facts in data/models/")
    accept_model.add_argument("profile", metavar="PROFILE", help="the built-in model profile the session is named for: rp-nova, not Retroid Pocket Nova")
    folder_part = parts.add_parser("folders", help="import each system's folder under the ROM folder from a layout file")
    folder_actions = folder_part.add_subparsers(dest="action", metavar="ACTION")
    import_folders = folder_actions.add_parser("import", help="store the layout's folder for each of reap's systems in data/folders.json")
    import_folders.add_argument("path", type=Path, metavar="PATH", help="the layout file, such as copy-library's layouts/esde.json")
    import_folders.add_argument("--frontend", default="esde", metavar="APP", help="the frontend whose stored scan must list each folder as a system (default: esde)")
    shader_part = parts.add_parser("shaders", help="read the shader pack inside the RetroArch APK reap installs")
    shader_actions = shader_part.add_subparsers(dest="action", metavar="ACTION")
    for action, text in (
        ("scan", "read every preset and parameter of the pack and report against the stored facts"),
        ("accept", "store what the pack holds in data/shaders/retroarch.json"),
    ):
        shader_action = shader_actions.add_parser(action, help=text)
        shader_action.add_argument("--apk", type=Path, default=None, metavar="FILE", help="read this APK, and download none (default: the one the pack's rules give, kept under var/sources/apks/)")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    out: TextIO | None = None,
    err: TextIO | None = None,
    cache: Any = None,
    scanners: dict[str, Any] | None = None,
    data: Path | None = None,
    adb: Any = None,
    ask: Callable[[str], str] | None = None,
    clock: Callable[[], str] | None = None,
    specs: dict[str, cores.Spec] | None = None,
    http: Http | None = None,
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.part is None or args.action is None:
        parser.print_help(out)
        return 1
    workspace = Workspace((args.workspace or Path.cwd()).resolve())
    if args.part == "models":
        return _models(args, workspace.var / "probes", data, adb, ask, clock, out, err)
    if args.part == "folders":
        try:
            return _folders(args, Path(data) if data else _checkout_data(args.repo or Path.cwd()), out, err)
        except ReapError as exc:
            print(f"reap-scan: error: {exc}", file=err)
            return 1
    if args.part == "shaders":
        try:
            return _shaders(args, workspace, Path(data) if data else _checkout_data(args.repo or Path.cwd()), http, out, err)
        except ReapError as exc:
            print(f"reap-scan: error: {exc}", file=err)
            return 1
    scanners = SCANNERS if scanners is None else scanners
    cache = cache or GitCache(workspace.var / "sources")
    try:
        data_dir = Path(data) if data else _checkout_data(args.repo or Path.cwd())
        if args.part == "cores":
            specs = cores.SPECS if specs is None else specs
            built = BuiltCores(http or Http(), workspace.var / "sources" / "cores")
            if args.action == "accept":
                return _accept_core(args.core, specs, cache, built, data_dir, out, err)
            return _scan_cores(args.cores or sorted(specs), specs, cache, built, data_dir, out)
        apps_dir = data_dir / "apps"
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


def _run_scanner(name: str, scanner: Any, cache: Any, release: Release, commit: str) -> appdata.Scan:
    """The scanner's result. A value outside the schema is the scanner's bug, and a scan with no keys means the
    scanner no longer finds them, so both are reported as scanner problems, never as every key gone."""
    try:
        scan = scanner.scan(GitTree(cache, scanner.SOURCE, commit, release.name))
    except ValueError as exc:
        raise ScanError(f"{name}'s scanner built a value outside the schema: {exc}") from exc
    if not scan.facts.keys:
        raise ScanError(f"{name}'s scanner found no keys")
    return scan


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
            scan = _run_scanner(name, scanner, cache, release, commit)
        except ScanError as exc:
            report = Report(name, release.name, commit, stored.source.release if stored else None)
            report.problems.append(str(exc))
        else:
            report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set(), mapping.shows() if mapping else set())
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
    diff = reproduce(stored, _run_scanner(name, scanner, cache, release, commit))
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
    release = scanner.newest(cache)
    commit = cache.fetch(scanner.SOURCE, release.ref, release.commit)
    scan = _run_scanner(name, scanner, cache, release, commit)
    report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set(), mapping.shows() if mapping else set())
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


def _spec(specs: dict[str, cores.Spec], core: str) -> cores.Spec:
    if core not in specs:
        raise ScanError(f"unknown core {core}; Specs exist for: {', '.join(sorted(specs))}")
    return specs[core]


def _against_built(core: str, spec: cores.Spec, read: OptionsReading | None, cache: Any, built: BuiltCores, commit: str) -> Checked:
    """The options read, checked against the core the buildbot built. A core that can't be had is a problem too: options
    nobody checked aren't accepted. A core whose options aren't read has nothing to check, and isn't downloaded."""
    if read is None:
        return Checked()
    try:
        return check(read, built.get(spec.build or core), commit, cache.committed(spec.repository, commit), spec.names_commit)
    except ScanError as exc:
        return Checked(f"couldn't check the options against the built core: {exc}")


def _built_in_options(data_dir: Path, core: str) -> list[cores.BuiltIn]:
    """The built-in values of core options, which a scan reports as Broken when the core no longer takes them: those for the core and
    those for a system, in defaults.yaml and each built-in profile."""
    tiers = [("", _yaml(data_dir / "defaults.yaml"))]
    tiers += [(f"profile {each.get('name')}: ", each) for each in _yaml(data_dir / "profiles.yaml").get("profiles") or []]
    found = []
    for tier, values in tiers:
        named = [(f"cores.{core}.options", (values.get("cores") or {}).get(core), False)]
        named += [(f"systems.{system}.options", spec, True) for system, spec in (values.get("systems") or {}).items()]
        for where, spec, of_a_system in named:
            options = (spec or {}).get("options") or {}
            found += [cores.BuiltIn(f"{tier}{where}", key, value, of_a_system) for key, value in options.items()]
    return found


def _yaml(path: Path) -> dict[str, Any]:
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


def _uses_of(data_dir: Path, core: str) -> tuple[appdata.CoreMapping | None, dict[str, appdata.Setting], list[cores.BuiltIn]]:
    """What reap's own data uses of a core's options, for cores.broken: its mapping, with the settings list it's checked
    against, and the built-in values."""
    mapping = appdata.load_core_mapping(data_dir / "cores", core)
    settings = appdata.load_settings(data_dir / "settings.json") if mapping is not None else {}
    return mapping, settings, _built_in_options(data_dir, core)


def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, data_dir: Path, out: TextIO) -> int:
    """Each core's facts at the head of its branch, reported against its stored facts, as _scan reports an
    app's: a scanner problem, anything Broken or a failed fetch fails the run; another changed fact doesn't. What was read is still compared when
    something else can't be: a frame, or the options."""
    failed = False
    for core in names:
        spec = _spec(specs, core)
        stored = appdata.load_core(data_dir / "cores", core)
        try:
            release = cores.newest(cache, spec)
            commit = cache.fetch(spec.repository, release.ref, release.commit)
        except ScanError as exc:
            print(f"{core}: couldn't fetch its source: {exc}", file=out)
            failed = True
            continue
        tree = GitTree(cache, spec.repository, commit)
        report = cores.CoreReport(core, release.name, commit, stored.source.commit if stored else None)
        try:
            name, where = cores.library_name(tree, spec)
        except ScanError as exc:
            report.problems.append(str(exc))
        else:
            problems, broken, natives, read = [], [], None, None
            try:
                natives = read_natives(tree, spec.native)
            except ScanError as exc:
                problems.append(str(exc))
            try:
                read = cores.options(tree, spec)
            except ScanError as exc:
                problems.append(str(exc))
            else:
                broken = cores.broken(stored, natives or {}, read, *_uses_of(data_dir, core))
                off_default, gone = cores.off_default(core, natives or {}, read), cores.gone_from_frames(core, natives or {}, read)
                problems += off_default
                broken += gone
                if off_default or gone:
                    natives = None
            report = cores.compare(core, release, stored, name, where, natives, read)
            checked = _against_built(core, spec, read, cache, built, commit)
            report.problems += problems + ([checked.problem] if checked.problem else [])
            report.broken += broken
            report.notes += checked.notes
        if spec.options is None:
            report.notes.append(NOT_READ)
        print(report.render(), file=out)
        failed |= report.failed
    return 1 if failed else 0


def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, data_dir: Path, out: TextIO, err: TextIO) -> int:
    """The facts at the head of the core's branch into data/cores/<core>.scan.json. A scanner problem, anything Broken or
    a failed fetch stops it; a stored file it can't read is replaced, and says so."""
    spec, cores_dir, stored = _spec(specs, core), data_dir / "cores", None
    try:
        stored = appdata.load_core(cores_dir, core)
    except ConfigError as exc:
        # load_core's message says to accept again, so accepting can't stop on it.
        print(f"{core}: the stored facts can't be read, so they're replaced as if there were none: {exc}", file=err)
    release = cores.newest(cache, spec)
    commit = cache.fetch(spec.repository, release.ref, release.commit)
    tree = GitTree(cache, spec.repository, commit)
    name, where = cores.library_name(tree, spec)
    natives = read_natives(tree, spec.native)
    read = cores.options(tree, spec)
    if broken := cores.broken(stored, natives, read, *_uses_of(data_dir, core)) + cores.gone_from_frames(core, natives, read):
        report = cores.compare(core, release, stored, name, where, None, read)
        report.broken += broken
        print(report.render(), file=out)
        print(f"{core}: not accepted while anything is Broken", file=out)
        return 1
    if off_default := cores.off_default(core, natives, read):
        raise ScanError("; ".join(off_default))
    native = {system: appdata.CoreFrame(reading.native, reading.at) for system, reading in natives.items()}
    checked = _against_built(core, spec, read, cache, built, commit)
    if checked.problem:
        raise ScanError(checked.problem)
    options, made_keys = (read.options, read.made_keys) if read else (None, {})
    appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name, native, options, made_keys))
    counts = " and ".join(_count(len(facts), word) for facts, word in ((native, "system"), (options, "option")) if facts)
    print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}{f', with {counts}' if counts else ''}", file=out)
    for note in ([NOT_READ] if spec.options is None else checked.notes):
        print(f"  {note}", file=out)
    return 0


def _uses(data_dir: Path) -> tuple[shaderpack.Use, ...]:
    """What reap's built-in shader names use of the pack, which a scan reports as Broken when the pack no longer gives
    it: for each look of `shaders:` in defaults.yaml, its presets and every parameter id it or a built-in profile sets
    for it; a profile that gives a look presets of its own is a use of its own."""
    defaults, profiles = _yaml(data_dir / "defaults.yaml"), _yaml(data_dir / "profiles.yaml").get("profiles") or []
    uses: dict[tuple[str, tuple[str, ...]], set[str]] = {}
    base: dict[str, tuple[str, ...]] = {}
    for label, table in [("shaders", defaults.get("shaders") or {}), *((f"profile {p.get('name')}", p.get("shaders") or {}) for p in profiles)]:
        for name, entry in table.items():
            presets = tuple(entry.get("presets") or base.get(name, ()))
            if label == "shaders" and presets:
                base[name] = presets
            if presets:
                uses.setdefault((name, presets), set()).update(entry.get("parameters") or {})
    return tuple(shaderpack.Use(f"shaders.{name}", presets, tuple(sorted(ids))) for (name, presets), ids in sorted(uses.items()))


def _shaders(args: argparse.Namespace, workspace: Workspace, data_dir: Path, http: Http | None, out: TextIO, err: TextIO) -> int:
    """`reap-scan shaders scan` and `accept`: the shader pack inside RetroArch's APK, read and reported against
    data/shaders/retroarch.json, and with `accept` stored there. The APK is `--apk`'s, or the one the pack's rules give
    for RetroArch's entry in defaults.yaml. As for an app, a scanner problem or anything Broken exits 1 and is never
    accepted, and a stored file `accept` can't read is replaced."""
    app = shaderpack.APP
    catalog = yaml.safe_load((data_dir / "defaults.yaml").read_text(encoding="utf-8"))["apps"][app]
    accept = args.action == "accept"
    try:
        stored = appdata.load_shaders(data_dir / "shaders", app)
    except ConfigError as exc:
        if not accept:
            raise
        # load_shaders' message says to accept again, so accepting can't stop on it.
        print(f"{app} shaders: the stored facts can't be read, so they're replaced as if there were none: {exc}", file=err)
        stored = None
    apk = args.apk
    if apk is None:
        try:
            apk = shaderpack.pack_apk(http or Http(), workspace.var / "sources" / "apks", workspace.cache / "packs", str(catalog["pack_id"]))
        except ScanError as exc:
            print(f"{app} shaders: couldn't fetch its APK: {exc}", file=out)
            return 1
    try:
        facts = shaderpack.read_pack(apk)
        if facts.build.package != catalog["package"]:
            raise ScanError(f"{apk.name} is {facts.build.package}, not reap's RetroArch, {catalog['package']}")
    except (ScanError, ApkError) as exc:
        report = shaderpack.ShaderReport(app, apk.name, "", str(stored.build.version_code) if stored else None)
        report.problems.append(str(exc))
    else:
        report = shaderpack.compare_shaders(stored, facts, _uses(data_dir))
    if not accept:
        print(report.render(), file=out)
        return 1 if report.failed else 0
    if report.failed:
        print(report.render(), file=out)
        print(f"{app} shaders: not accepted while a scanner problem is open or anything is Broken", file=out)
        return 1
    appdata.save_shaders(data_dir / "shaders", facts)
    print(f"{app} shaders: accepted {facts.build.version_name} (build {facts.build.version_code}): {shaderpack.summary(facts)}", file=out)
    return 0


def _models(args: argparse.Namespace, probes_dir: Path, data: Path | None, adb: Any, ask: Any, clock: Any, out: TextIO, err: TextIO) -> int:
    try:
        data_dir = Path(data) if data else _checkout_data(args.repo or Path.cwd())
        profiles = yaml.safe_load((data_dir / "profiles.yaml").read_text(encoding="utf-8"))["profiles"]
        if args.action == "accept":
            return _accept_model(args.profile, profiles, probes_dir, data_dir / "models", out)
        today = clock() if clock else datetime.date.today().isoformat()
        slots = _slots(args.slots)
        return _probe(args.device, profiles, probes_dir, data_dir / "models", adb or Adb(), ask or _ask, today, out, err, slots, args.screen)
    except ReapError as exc:
        print(f"reap-scan: error: {exc}", file=err)
        return 1


def _folders(args: argparse.Namespace, data_dir: Path, out: TextIO, err: TextIO) -> int:
    """data/folders.json from the layout at PATH: one folder for each of reap's systems (defaults.yaml's), each a
    system of the frontend's stored scan. Nothing is written while anything is wrong."""
    systems = set(yaml.safe_load((data_dir / "defaults.yaml").read_text(encoding="utf-8"))["systems"])
    table = folders.read_layout(args.path, systems)
    problems = folders.check_against_scan(table, appdata.load_stored(data_dir / "apps", args.frontend))
    if problems:
        print(f"reap-scan: error: {args.path} not imported, checked against {args.frontend}'s stored scan:", file=err)
        for problem in problems:
            print(f"  {problem}", file=err)
        return 1
    label = folders.layout_label(args.path)
    appdata.save_folders(data_dir, table)
    print(f"folders: imported {len(table.folders)} systems from {args.path} ({label}, reviewed {table.reviewed['release']})", file=out)
    return 0


def _ask(prompt: str) -> str:
    return input(f"{prompt} ")


def _slots(given: str | None) -> tuple[str, ...] | None:
    """`--slots l2,r2` as a tuple of slot names, each one of SLOTS; None when not given."""
    if given is None:
        return None
    slots = tuple(part.strip() for part in given.split(",") if part.strip())
    unknown = [slot for slot in slots if slot not in appdata.SLOTS]
    if unknown or not slots:
        raise ScanError(f"--slots: unknown slot {unknown[0]}; the slots are {', '.join(appdata.SLOTS)}" if unknown else "--slots names at least one slot")
    return slots


def _probe(
    device: str | None, profiles: list[dict], probes_dir: Path, models_dir: Path, adb: Any, ask: Any, today: str, out: TextIO, err: TextIO,
    slots: tuple[str, ...] | None = None, screen: bool = False,
) -> int:
    dev = models.choose_device(adb, device)
    try:
        session = models.probe(dev, ask, out, profiles, today, slots, lambda profile, model: models.known_facts(probes_dir, models_dir, profile, model, today), screen)
    except models.Refused as exc:
        folder = models.write_refused(probes_dir, exc)
        raise ScanError(f"{exc}; what it read is in {folder / 'raw'}") from None
    except models.Aborted as exc:
        folder = models.write_aborted(probes_dir, exc)
        print(f"reap-scan: the probe was stopped; what it read is in {folder / 'raw'}", file=err)
        return 1
    except (EOFError, KeyboardInterrupt):  # stopped while getprop was read, before the session had a name
        print("reap-scan: the probe was stopped; nothing was written", file=err)
        return 1
    folder = models.write_session(probes_dir, session)
    print(f"wrote {folder}", file=out)
    for warning in session.warnings:
        print(f"warning: {warning}", file=out)
    facts = session.facts
    # Only a model a built-in profile matches is compared: an unknown model's slug can still be a profile's name.
    if _other_model(facts, _matched_model(profiles, facts.profile)) is None:
        for line in models.compare_model(facts, appdata.load_model(models_dir, facts.profile)):
            print(line, file=out)
    return 0


def _matched_model(profiles: list[dict], name: str) -> str | None:
    """The model string the built-in profile `name` matches, or None."""
    return next(((entry.get("match") or {}).get("model") for entry in profiles if entry.get("name") == name), None)


def _other_model(facts: appdata.StoredModel, model: str | None) -> str | None:
    """The model string of a block that wasn't probed on `model`, or None when each was."""
    return next((each for each in facts.probed_on() if each != model), None)


def _accept_model(profile: str, profiles: list[dict], probes_dir: Path, models_dir: Path, out: TextIO) -> int:
    """The latest session's facts into data/models/<profile>.json. Only for a built-in profile, and a session of the
    model it matches: load_builtin refuses a models file for any other name, on every reap command."""
    if not any(entry.get("name") == profile for entry in profiles):
        named = ", ".join(f"{entry['name']} ({entry['match']['model']})" for entry in profiles if (entry.get("match") or {}).get("model"))
        raise ScanError(f"no built-in profile named {profile}; add one first, or name one of: {named}")
    folder = models.latest_session(probes_dir, profile)
    if folder is None:
        raise ScanError(f"no probe session for {profile} under {probes_dir}")
    facts = folder / "facts.json"
    model = models.session_facts(folder)
    if model is None:  # write_session always writes it, so only a hand deletion gets here
        raise ScanError(f"{folder} has no facts.json; probe again")
    if model.profile != profile:
        raise ScanError(f"{facts} is for {model.profile}, not {profile}")
    matched = _matched_model(profiles, profile)
    if (other := _other_model(model, matched)) is not None:
        raise ScanError(f"{facts} is for model {other}, not {profile}'s {matched}")
    appdata.save_model(models_dir, model)
    print(f"{profile}: accepted {folder / 'facts.json'} into {models_dir / f'{profile}.json'}", file=out)
    return 0
