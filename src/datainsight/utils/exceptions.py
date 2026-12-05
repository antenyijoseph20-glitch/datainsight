
class DataInsightError(Exception):
    """Base exception for DataInsight."""


class DataLoadError(DataInsightError):
    """Raised when a dataset cannot be loaded."""


class UnsupportedFileTypeError(DataLoadError):
    """Raised when an uploaded file has an unsupported format."""
