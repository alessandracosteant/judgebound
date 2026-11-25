"""judgebound: finite-sample bounds for LLM-judge behavior rates."""

__version__ = "0.1.0.dev0"

from judgebound.api import estimate, plan, suggest

__all__ = ["__version__", "estimate", "plan", "suggest"]
