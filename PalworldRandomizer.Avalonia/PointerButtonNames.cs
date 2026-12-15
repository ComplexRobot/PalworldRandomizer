using Avalonia.Input;
using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// Presentation's name of each mouse button, by Avalonia's kind of the press or release of that button.
/// </summary>
internal static class PointerButtonNames {
    /// <summary>
    /// The name of each mouse button, by the change of the pointer that a press or a release of the button makes.
    /// </summary>
    public static IReadOnlyDictionary<PointerUpdateKind, PointerButton> ByUpdateKind { get; } =
        new Dictionary<PointerUpdateKind, PointerButton> {
            [PointerUpdateKind.LeftButtonPressed] = PointerButton.Left,
            [PointerUpdateKind.LeftButtonReleased] = PointerButton.Left,
            [PointerUpdateKind.MiddleButtonPressed] = PointerButton.Middle,
            [PointerUpdateKind.MiddleButtonReleased] = PointerButton.Middle,
            [PointerUpdateKind.RightButtonPressed] = PointerButton.Right,
            [PointerUpdateKind.RightButtonReleased] = PointerButton.Right,
            [PointerUpdateKind.XButton1Pressed] = PointerButton.Back,
            [PointerUpdateKind.XButton1Released] = PointerButton.Back,
            [PointerUpdateKind.XButton2Pressed] = PointerButton.Forward,
            [PointerUpdateKind.XButton2Released] = PointerButton.Forward,
        };
}