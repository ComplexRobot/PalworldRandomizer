# The AT-SPI bindings at version 2.0 and GLib, for the modules of the driver that read the accessibility bus.
import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib

__all__ = ["Atspi", "GLib"]
