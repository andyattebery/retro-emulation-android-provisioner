class ReapError(Exception):
    """An error reap reports to the user and stops on (exit code 1)."""


class ConfigError(ReapError):
    """config.yaml or the built-in data is invalid."""


class DeviceError(ReapError):
    """adb failed, or there is no usable device."""
