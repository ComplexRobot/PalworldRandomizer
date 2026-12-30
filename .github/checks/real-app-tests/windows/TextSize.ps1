# Sets the text size that the user chooses in the accessibility settings of Windows, as a factor from 1 to 2.25. The
# settings of Windows set it through the same class, and Windows tells the running apps. Fails unless Windows then
# names the factor.
param([double]$factor)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$reader = [Windows.UI.ViewManagement.UISettings,Windows.UI.ViewManagement,ContentType=WindowsRuntime]
$store = [Windows.UI.ViewManagement.Core.UISettingsController,Windows.UI.ViewManagement.Core,ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and
    $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }
$request = @($asTask)[0].MakeGenericMethod($store).Invoke($null, @($store::RequestDefaultAsync()))
$request.Result.SetTextScaleFactor($factor)

if ($reader::new().TextScaleFactor -ne $factor) { throw 'Windows kept its text size.' }