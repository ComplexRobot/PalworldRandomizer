# UI Automation through the package comtypes, which makes the module INTERFACES from the type library in the system: its
# interfaces with their methods and its constants. Lets this thread call the objects of any thread, which comtypes asks
# the system for as it loads.
import sys

MULTITHREADED = 0
sys.coinit_flags = MULTITHREADED

import comtypes.client
from comtypes import COMError

INTERFACES = comtypes.client.GetModule("UIAutomationCore.dll")

__all__ = ["COMError", "INTERFACES", "new_automation"]


# A new object of UI Automation, from which every read starts.
def new_automation() -> INTERFACES.IUIAutomation:
    return comtypes.client.CreateObject(INTERFACES.CUIAutomation, interface=INTERFACES.IUIAutomation)
