using Avalonia.Controls;

namespace ShellTests;

/// <summary>
/// Shows controls in headless windows for the tests.
/// </summary>
public static class TestWindows {
    /// <summary>
    /// Puts <paramref name="content"/> into a new headless window of the given size and shows the window.
    /// </summary>
    /// <param name="content">The control the window holds.</param>
    /// <param name="width">The width of the window.</param>
    /// <param name="height">The height of the window.</param>
    /// <returns>The window, shown.</returns>
    public static Window Show(Control content, double width, double height) {
        Window window = new() { Content = content, Width = width, Height = height };
        window.Show();
        return window;
    }
}