using NUnit.Framework;
using PalworldRandomizer.Presentation.Input;

namespace ServicesTests;

/// <summary>
/// Tests of the system whose shortcut keys the shell input takes in a web browser, by the platform the browser reports.
/// </summary>
public sealed class ShortcutSystemsTests {
    /// <summary>
    /// A browser that reports a platform of macOS gets the keys of macOS, and one that reports the platform of Windows,
    /// Linux or no platform gets the keys of Windows and Linux.
    /// </summary>
    /// <param name="platform">The platform that the browser reports.</param>
    /// <param name="expected">The system whose keys the browser gets.</param>
    [TestCase("MacIntel", ShortcutSystem.MacOS)]
    [TestCase("MacPPC", ShortcutSystem.MacOS)]
    [TestCase("Win32", ShortcutSystem.WindowsAndLinux)]
    [TestCase("Linux x86_64", ShortcutSystem.WindowsAndLinux)]
    [TestCase("", ShortcutSystem.WindowsAndLinux)]
    [TestCase(null, ShortcutSystem.WindowsAndLinux)]
    public void BrowserPlatformGivesTheSystem(string? platform, ShortcutSystem expected) =>
        Assert.That(ShortcutSystems.OfBrowserPlatform(platform), Is.EqualTo(expected));
}