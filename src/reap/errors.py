class ReapError(Exception):
    """An error reap reports to the user and stops on (exit code 1)."""


class ConfigError(ReapError):
    """config.yaml or the built-in data is invalid."""


class DeviceError(ReapError):
    """adb failed, or there is no usable device."""


class NetError(ReapError):
    """A download or API request failed. `status` is the HTTP status of an answer that refuses it; None when none came."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class ResolveError(ReapError):
    """A pack entry could not be resolved to one APK."""


class ApkError(ReapError):
    """A file is not a readable APK."""


class CoreError(ReapError):
    """A RetroArch core could not be downloaded, checked or sideloaded."""


class ThemeError(ReapError):
    """A theme of a frontend's own list can't be had, or the list can't."""


class LibraryError(ReapError):
    """Your copy tool couldn't be started, or its answer isn't a report reap can go by."""


class SecretError(ReapError):
    """A secret your config names can't be looked up. Its text never holds the secret, nor text of a file or a command that may."""


class CacheError(ReapError):
    """A file in reap's download cache can't be read or written."""


class ScanError(ReapError):
    """reap-scan couldn't fetch or read an app's source, or a scanner found something it can't read."""
