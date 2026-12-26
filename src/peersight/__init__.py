"""
PeerSight: AI Academic Paper Reviewer
"""

__version__ = "0.9.0"

from .api import ReviewError, review  # noqa: E402

__all__ = ["__version__", "review", "ReviewError"]
