from driver.commands import run_command
from windows.powershell import POWERSHELL

LIMIT_SECONDS = 60

# Prints the text size, sets the one that takes the place of {factor} and fails unless the system then names it. The
# settings of Windows set it through the same class, and Windows tells the running apps.
SET_TEXT_SIZE = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$reader = [Windows.UI.ViewManagement.UISettings,Windows.UI.ViewManagement,ContentType=WindowsRuntime]
$store = [Windows.UI.ViewManagement.Core.UISettingsController,Windows.UI.ViewManagement.Core,ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{ $_.Name -eq 'AsTask' -and
    $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }}
$reader::new().TextScaleFactor
$request = @($asTask)[0].MakeGenericMethod($store).Invoke($null, @($store::RequestDefaultAsync()))
$request.Result.SetTextScaleFactor({factor})
if ($reader::new().TextScaleFactor -ne {factor}) {{ throw 'Windows kept its text size.' }}
"""


# Sets the text size that the user chooses in the accessibility settings of Windows, in percent from 100 to 225, and
# returns the one before.
def set_text_size(percent: int) -> int:
    before = run_command([*POWERSHELL, SET_TEXT_SIZE.format(factor=percent / 100)], LIMIT_SECONDS)
    return round(float(before) * 100)
