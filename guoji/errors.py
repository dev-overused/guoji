"""Errors that map to CLI exit codes."""


class GuojiError(Exception):
    """Base error, shown to the user without a traceback."""

    exit_code = 1


class AlreadyActive(GuojiError):
    """A sandbox already exists in this project."""


class NotActive(GuojiError):
    """There is no sandbox to work with."""


class ConfigError(GuojiError):
    """guoji.json is malformed."""


class RestorePending(GuojiError):
    """A restore needs a decision from the user."""

    exit_code = 2
