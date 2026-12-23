import subprocess

from driver.driver_error import DriverError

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
    try:
        before = subprocess.run(["powershell", "-NoProfile", "-Command",
            SET_TEXT_SIZE.format(factor=percent / 100)], capture_output=True, check=True, text=True,
            timeout=LIMIT_SECONDS).stdout
    except subprocess.CalledProcessError as error:
        raise DriverError(f"the text size could not be set to {percent} %: {error.stderr}") from error
    except (OSError, subprocess.TimeoutExpired) as error:
        raise DriverError(f"the text size could not be set to {percent} %: {error}") from error

    return round(float(before) * 100)
