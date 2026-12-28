# The seconds that the checks of the browser app wait for it, in headless Chromium and in the real browsers.

# For the first start. The limit only ends a hang, because a slow machine is no fault of the app.
START_SECONDS = 60

# For the start after a reload, which finds the files of the app in the cache. The slowest healthy one took 1.5 seconds,
# in Firefox on Windows. A splash that waits for the files of .NET stays for 15 seconds and longer.
RELOAD_SECONDS = 10

# For .NET, once the app runs. Chrome can hold the files of .NET back, which has taken up to 30 seconds.
DOTNET_SECONDS = 60

# For the end of a loading of the game data while .NET runs. The limit only ends a hang.
LOAD_WITH_DOTNET_SECONDS = 60

# For Setup to say that the game data is loaded, or for .NET to refuse a file, which both can begin with the start of
# .NET. The limit only ends a hang.
LOAD_SECONDS = DOTNET_SECONDS + LOAD_WITH_DOTNET_SECONDS

# For the page or the browser to show or to report what a step brings about.
STEP_SECONDS = 20
