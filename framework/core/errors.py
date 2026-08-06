class FrameworkError(Exception):
    """Base for everything this engine raises deliberately."""


class ConfigError(FrameworkError):
    """experiment.yaml is wrong. Raised by `validate`, before any money is spent."""


class BudgetExceeded(FrameworkError):
    """The cost governor stopped the run. Never caught and retried."""


class TransientError(FrameworkError):
    """Worth retrying: 429, 5xx, timeouts, connection resets."""


class PermanentError(FrameworkError):
    """Not worth retrying: 400, 401, 404, unknown model. Goes to the dead-letter table."""
