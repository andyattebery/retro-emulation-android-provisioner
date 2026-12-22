"""Apps: each app's stored scan and checked mapping, the folder table and the cores' facts, each loaded once."""

from __future__ import annotations

from pathlib import Path

from reap.appdata.common import data_dir
from reap.appdata.cores import StoredCore, load_core
from reap.appdata.folders import load_folders
from reap.appdata.mapping import Mapping, check_mapping, load_mapping
from reap.appdata.scan import StoredScan, load_stored
from reap.appdata.settings import Setting, load_settings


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

    @property
    def settings(self) -> dict[str, Setting]:
        if self._settings is None:
            self._settings = load_settings()
        return self._settings

    def stored(self, app: str) -> StoredScan | None:
        if app not in self._stored:
            self._stored[app] = load_stored(self.apps_dir, app)
        return self._stored[app]

    def mapping(self, app: str) -> Mapping | None:
        if app not in self._mappings:
            stored = self.stored(app)
            mapping = load_mapping(self.apps_dir, app)
            if mapping is not None:
                check_mapping(mapping, stored, self.settings)
            self._mappings[app] = mapping
        return self._mappings[app]

    def folders(self) -> dict[str, str]:
        """Each system id's folder under the ROM folder, from folders.json beside `apps_dir`; empty when there's none."""
        if self._folders is None:
            table = load_folders(self.apps_dir.parent)
            self._folders = table.folders if table is not None else {}
        return self._folders

    def core(self, core: str) -> StoredCore | None:
        """A core's stored facts, from cores/<core>.scan.json beside `apps_dir`; None when it has none."""
        if core not in self._cores:
            self._cores[core] = load_core(self.apps_dir.parent / "cores", core)
        return self._cores[core]
