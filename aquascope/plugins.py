import logging
from importlib.metadata import entry_points

logger = logging.getLogger(__name__)


def discover_collectors():
    discovered = {}

    for ep in entry_points(group="aquascope.collectors"):
        try:
            provider = ep.load()

            discovered[ep.name] = {
                "collector": provider["collector"],
                "metadata": provider["metadata"],
            }

        except Exception:
            logger.warning(
                "Skipping broken plugin %r",
                ep.name,
                exc_info=True,
            )

    return discovered
