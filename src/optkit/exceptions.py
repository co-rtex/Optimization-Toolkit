"""Domain-specific exceptions for the toolkit."""


class OptkitError(Exception):
    """Base exception for the package."""


class InputValidationError(OptkitError):
    """Raised when a problem input payload is invalid."""


class UnsupportedSolverError(OptkitError):
    """Raised when a solver cannot handle a problem type."""


class SolverExecutionError(OptkitError):
    """Raised when a solver fails unexpectedly."""
