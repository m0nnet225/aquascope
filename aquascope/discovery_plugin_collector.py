
import logging
from importlib.metadata import entry_points

# Create a logger to report problems during plugin discovery.
logger = logging.getLogger(__name__)


def discover_collectors():
    """Discover external collector plugins installed in AquaScope."""

    # Store the discovered plugins in a dictionary.
    discovered = {}

    # Search for installed plugins in the "aquascope.collectors" group.
    for ep in entry_points(group="aquascope.collectors"):

        try:
            # Load the plugin and retrieve its provider.
            provider = ep.load()

            # Register the plugin using its entry-point name.
            # Each plugin provides a collector class and its metadata.
            discovered[ep.name] = {
                "collector": provider["collector"],
                "metadata": provider["metadata"],
            }

        except Exception:
            # If a plugin fails to load or has missing required keys,
            # log a warning and continue discovering other plugins.
            logger.warning(
                "Skipping broken plugin %r",
                ep.name,
                exc_info=True,  
            )

    # Return all successfully discovered plugins.
    return discovered
