"""Apps: each app's stored scan and checked mapping, the folder table, the cores' facts and checked mappings, and the shader
facts, each loaded once."""

from __future__ import annotations

from pathlib import Path

from reap.appdata.common import data_dir
from reap.appdata.coremap import CoreMapping, core_mapping_problems, load_core_mapping
from reap.appdata.cores import StoredCore, load_core
from reap.appdata.folders import load_folders
from reap.appdata.mapping import Mapping, check_mapping, load_mapping
from reap.appdata.scan import StoredScan, load_stored
from reap.appdata.settings import Setting, load_settings
from reap.appdata.shaders import ShaderFacts, load_shaders
from reap.errors import ConfigError

_UNREAD = object()  # the shader facts haven't been asked for yet


class Apps:
    """Each app's stored scan and checked mapping, each loaded once, on first use, from `apps_dir` (the shipped
    data/apps by default), and the folder table and each core's stored facts beside it. A mapping is checked against
    the stored scan and `settings` (the shipped settings list by default) when it is loaded; one that fails raises its
    ConfigError every time it is asked for."""

    def __init__(self, apps_dir: Path | None = None, settings: dict[str, Setting] | None = None):
        self.apps_dir = Path(apps_dir) if apps_dir is not None else data_dir() / "apps"
        self._settings = settings
        self._stored: dict[str, StoredScan | None] = {}
        self._mappings: dict[str, Mapping | None] = {}
        self._folders: dict[str, str] | None = None
        self._cores: dict[str, StoredCore | None] = {}
        self._core_mappings: dict[str, CoreMapping | None] = {}
        self._pack: object = _UNREAD

    @property
    def settings(self) -> dict[str, Setting]:
        if self._settings is None:
            self._settings = load_settings()
        return self._settings

    def stored(self, app: str) -> StoredScan | None:
        if app not in self._stored:
            self._stored[app] = load_stored(self.apps_dir, app)
        return self._stored[app]

    def scanned(self) -> list[str]:
        """Every app reap has a stored scan of, by its key."""
        return sorted(path.name.removesuffix(".scan.json") for path in self.apps_dir.glob("*.scan.json"))

    def mapping(self, app: str) -> Mapping | None:
        if app not in self._mappings:
            stored = self.stored(app)
            mapping = load_mapping(self.apps_dir, app)
            if mapping is not None:
                check_mapping(mapping, stored, self.settings)
            self._mappings[app] = mapping
        return self._mappings[app]

    def accounts(self) -> dict[str, tuple[str, ...]]:
        """Each account some app's mapping has a block for, with the parts the mappings name between them. A mapping that doesn't load
        gives none: it is that app's problem in `plan`."""
        got: dict[str, dict[str, None]] = {}
        for path in sorted(self.apps_dir.glob("*.yaml")):
            try:
                mapping = self.mapping(path.stem)
            except ConfigError:
                continue
            for name, parts in mapping.accounts.items():
                got.setdefault(name, {}).update(dict.fromkeys(parts))
        return {name: tuple(parts) for name, parts in got.items()}

    def folders(self) -> dict[str, str]:
        """Each system id's folder under the ROM folder, from folders.json beside `apps_dir`; empty when there's none."""
        if self._folders is None:
            table = load_folders(self.apps_dir.parent)
            self._folders = table.folders if table is not None else {}
        return self._folders

    def core(self, core: str) -> StoredCore | None:
        """A core's stored facts, from cores/<core>.scan.json beside `apps_dir`; None when it has none."""
        if core not in self._cores:
            # by the list, not by whether the file opens: where the file system ignores case, Gambatte's would
            self._cores[core] = load_core(self.apps_dir.parent / "cores", core) if core in self.cores() else None
        return self._cores[core]

    def core_mapping(self, core: str) -> CoreMapping | None:
        """A core's mapping, from cores/<core>.yaml beside `apps_dir`; None when it has none. It is checked against the core's stored
        facts and the settings list when it is loaded; one that fails raises its ConfigError every time it is asked for."""
        if core not in self._core_mappings:
            stored = self.core(core)
            mapping = load_core_mapping(self.apps_dir.parent / "cores", core) if stored is not None else None
            if mapping is not None and (problems := core_mapping_problems(mapping, stored.options, stored.native, self.settings)):
                raise ConfigError(f"{core}.yaml:\n  " + "\n  ".join(problems))
            self._core_mappings[core] = mapping
        return self._core_mappings[core]

    def cores(self) -> list[str]:
        """Every core reap has stored facts of, by its name."""
        return sorted(path.name.removesuffix(".scan.json") for path in (self.apps_dir.parent / "cores").glob("*.scan.json"))

    def shader_pack(self) -> ShaderFacts | None:
        """The shader facts reap ships, from the one file in shaders/ beside `apps_dir` (RetroArch's); None when there's
        none. The table of shader names is one app's pack's, so two files are refused. Loading takes about 0.08 s, so it
        happens once, and only when something asks."""
        if self._pack is _UNREAD:
            folder = self.apps_dir.parent / "shaders"
            files = sorted(folder.glob("*.json")) if folder.is_dir() else []
            if len(files) > 1:
                raise ConfigError(f"{folder}: shader facts for {' and '.join(path.stem for path in files)}; the table of shader names is one app's")
            self._pack = load_shaders(folder, files[0].stem) if files else None
        return self._pack  # type: ignore[return-value]
