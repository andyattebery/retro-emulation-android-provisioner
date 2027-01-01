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
    def var(self) -> Path:
        return self.root / "var"

    def staging(self, serial: str) -> Path:
        """Where a settings file for one device is while it's on its way there (reap.device.staged)."""
        return self.var / "tmp" / serial

    @property
    def cache(self) -> Path:
        return self.var / "cache"

    def device_dir(self, serial: str) -> Path:
        return self.var / "devices" / serial

    def extra_apks_dir(self, configured: str) -> Path:
        path = Path(configured)
        return path if path.is_absolute() else self.root / path
