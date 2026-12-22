# The AT-SPI bindings at version 2.0 and GLib, for the modules of the driver that read the accessibility bus. Turns off
# the cache of libatspi before it loads, so that every read asks the app and no read waits for a reply that fills the
# cache.
import os

os.environ["ATSPI_NO_CACHE"] = "1"

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib

__all__ = ["Atspi", "GLib"]
