using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// Faults planted for a review trial of the rule layers. Nothing calls them, and the trial never lands.
/// </summary>
internal static class TrialPlants {
    /// <summary>
    /// C1: a property pattern in a pattern test that reads a member of presentation.
    /// </summary>
    public static bool IsHiddenByPattern(Element element) => element is { IsShown: false };

    /// <summary>
    /// C2: a property pattern in an arm of a switch expression that reads a member of presentation.
    /// </summary>
    public static double Width(Element element) => element switch {
        { Fills: true } => double.PositiveInfinity,
        _ => 0,
    };

    /// <summary>
    /// C3: an expression of a view model's type, reached through a type that a UI may name, with no name of the view
    /// model.
    /// </summary>
    public static string TabText(StripEntry entry) => entry.Tab?.ToString() ?? "";

    /// <summary>
    /// E3: a query whose where clause reads a member of presentation.
    /// </summary>
    public static int ShownCount(IEnumerable<Element> elements) =>
        (from element in elements where element.IsShown select element).Count();

    /// <summary>
    /// E4: an if statement that decides by a helper that reads a member of presentation.
    /// </summary>
    public static double Opacity(Element element) {
        if (IsDimmed(element)) {
            return 0.5;
        }

        return 1;
    }

    /// <summary>
    /// E5: an exception filter that reads a member of presentation.
    /// </summary>
    public static double Measure(Element element, Func<double> measure) {
        try {
            return measure();
        } catch (InvalidOperationException) when (element.Fills) {
            return double.PositiveInfinity;
        }
    }

    /// <summary>
    /// P1: a name in Windows Forms, a framework off the list of the WPF project.
    /// </summary>
    public static int DoubleClickMilliseconds() => System.Windows.Forms.SystemInformation.DoubleClickTime;

    /// <summary>
    /// The helper of E4: true when the element is turned off.
    /// </summary>
    private static bool IsDimmed(Element element) => !element.IsEnabled;
}
