"""
PeerSight: AI Academic Paper Reviewer
"""

__version__ = "1.1.2"

from .api import ReviewError, review  # noqa: E402

__all__ = ["__version__", "review", "ReviewError"]
