# The AT-SPI bindings at version 2.0 and GLib, for the modules of the driver that read the accessibility bus. Loading
# them loads PyGObject's overrides of GLib, which warn that GLib functions the driver does not call are deprecated, so
# that import ignores PyGObject's deprecation warnings.
import warnings

import gi

gi.require_version("Atspi", "2.0")

with warnings.catch_warnings():
    warnings.simplefilter("ignore", gi.PyGIDeprecationWarning)
    from gi.repository import Atspi, GLib

__all__ = ["Atspi", "GLib"]
