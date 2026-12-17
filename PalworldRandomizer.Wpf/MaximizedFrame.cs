using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Media;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// The frame by which Windows lets a maximized window reach past each edge of its screen: the sizing border and the
/// padding around it, as the system metrics give them for the window's DPI.
/// </summary>
internal static partial class MaximizedFrame {
    /// <summary>
    /// The index of the width of the sizing border among the system metrics, <c>SM_CXSIZEFRAME</c>.
    /// </summary>
    private const int _sizingBorderWidthIndex = 32;

    /// <summary>
    /// The index of the height of the sizing border among the system metrics, <c>SM_CYSIZEFRAME</c>.
    /// </summary>
    private const int _sizingBorderHeightIndex = 33;

    /// <summary>
    /// The index of the padding around the sizing border among the system metrics, <c>SM_CXPADDEDBORDER</c>.
    /// </summary>
    private const int _borderPaddingIndex = 92;

    /// <summary>
    /// The frame of <paramref name="window"/> at its DPI, in device-independent units.
    /// </summary>
    public static Thickness Of(Window window) {
        DpiScale scale = VisualTreeHelper.GetDpi(window);
        uint dotsPerInch = (uint)scale.PixelsPerInchX;
        int padding = GetSystemMetricsForDpi(_borderPaddingIndex, dotsPerInch);
        double width = (GetSystemMetricsForDpi(_sizingBorderWidthIndex, dotsPerInch) + padding) / scale.DpiScaleX;
        double height = (GetSystemMetricsForDpi(_sizingBorderHeightIndex, dotsPerInch) + padding) / scale.DpiScaleY;
        return new(width, height, width, height);
    }

    /// <summary>
    /// The system metric at <paramref name="index"/>, in pixels at <paramref name="dotsPerInch"/>.
    /// </summary>
    [LibraryImport("user32.dll")]
    private static partial int GetSystemMetricsForDpi(int index, uint dotsPerInch);
}