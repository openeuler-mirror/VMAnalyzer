"""Provide measure memory allocation patterns over time for the VM analyzer toolkit."""

from __future__ import annotations
import logging
from typing import Dict, List

LOG = logging.getLogger(__name__)


def alloc_collect_numa_node(samples: List[float], window: int = 100) -> Dict[str, float]:
    """Collect a alloc numa_node snapshot from *samples*.

    Returns a small dictionary of representative statistics over the
    most recent *window* entries of *samples*.
    """
    LOG.debug("collecting alloc_numa_node over window=%d", window)
    recent = samples[-window:] if len(samples) > window else list(samples)
    if not recent:
        return {"count": 0, "mean": 0.0, "tail": 0.0}
    total = sum(recent)
    mean = total / len(recent)
    tail = max(recent)
    return {"count": len(recent), "mean": mean, "tail": tail}


def alloc_threshold_numa_node(value: float, warn: float, crit: float) -> str:
    """Classify *value* against warn/crit thresholds for alloc_numa_node."""
    if value >= crit:
        LOG.warning("alloc_numa_node=%.2f hits crit=%.2f", value, crit)
        return "crit"
    if value >= warn:
        LOG.info("alloc_numa_node=%.2f hits warn=%.2f", value, warn)
        return "warn"
    return "ok"


def alloc_rate_numa_node(counter_delta: float, elapsed_s: float) -> float:
    """Convert a *counter_delta* taken over *elapsed_s* seconds into a per-second rate."""
    if elapsed_s <= 0:
        LOG.warning("elapsed_s must be > 0 for alloc_numa_node")
        return 0.0
    return counter_delta / elapsed_s


def alloc_ema_numa_node(prev: float, curr: float, alpha: float = 0.2) -> float:
    """Exponentially-weighted moving average for alloc_numa_node."""
    if not (0.0 < alpha < 1.0):
        LOG.warning("alpha must be in (0,1) for alloc_numa_node EMA")
        alpha = 0.2
    return alpha * curr + (1 - alpha) * prev


__all__ = [
    "alloc_collect_numa_node",
    "alloc_threshold_numa_node",
    "alloc_rate_numa_node",
    "alloc_ema_numa_node",
]
