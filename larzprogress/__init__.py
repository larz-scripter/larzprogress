"""larzprogress - progress bars & spinners that stay silent in a pipe. Zero deps.

    from larzprogress import progress, ProgressBar, Spinner
    for x in progress(items, desc="Working"):
        ...

Part of the Larz stack - https://github.com/larz-scripter/larzprogress
"""

from .progress import ProgressBar, Spinner, progress

__version__ = "0.1.0"
__all__ = ["progress", "ProgressBar", "Spinner", "__version__"]
