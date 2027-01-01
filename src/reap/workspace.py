from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Workspace:
    """The folder reap works in (docs/topics/cli.md#workspace)."""

    root: Path

    @property
    def config_path(self) -> Path:
        return self.root / "config.yaml"

    @property
    def secrets_path(self) -> Path:
        return self.root / "secrets.yaml"

    @property
    def themes_dir(self) -> Path:
        """Where you keep a frontend's themes, for reap to copy to a device (docs/topics/writing.md#a-theme-copied-from-your-computer)."""
        return self.root / "themes"

    @property
    def var(self) -> Path:
        return self.root / "var"

    def staging(self, serial: str) -> Path:
        """Where a settings file for one device is while it's on its way there (reap.device.staged)."""
        return self.var / "tmp" / serial

    @property
    def cache(self) -> Path:
        return self.var / "cache"

    @property
    def downloaded_themes(self) -> Path:
        """The themes reap downloaded from a frontend's own list, a folder for each frontend (reap.themelist)."""
        return self.cache / "themes"

    def device_dir(self, serial: str) -> Path:
        return self.var / "devices" / serial

    def extra_apks_dir(self, configured: str) -> Path:
        path = Path(configured)
        return path if path.is_absolute() else self.root / path
