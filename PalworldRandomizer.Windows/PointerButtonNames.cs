using System.Windows.Input;
using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The shell input's name of each mouse button.
/// </summary>
internal static class PointerButtonNames {
    /// <summary>
    /// The shell input's name of each mouse button, by WPF's name of the button.
    /// </summary>
    public static readonly IReadOnlyDictionary<MouseButton, PointerButton> ByMouseButton =
        new Dictionary<MouseButton, PointerButton> {
            [MouseButton.Left] = PointerButton.Left,
            [MouseButton.Middle] = PointerButton.Middle,
            [MouseButton.Right] = PointerButton.Right,
            [MouseButton.XButton1] = PointerButton.Back,
            [MouseButton.XButton2] = PointerButton.Forward,
        };
}