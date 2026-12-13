using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless;
using Avalonia.Input;
using Avalonia.Threading;

namespace ShellTests;

/// <summary>
/// Sends clicks, keys and typed text to headless windows for the tests, and lets the window settle after each.
/// </summary>
public static class TestInput {
    /// <summary>
    /// Presses and releases <paramref name="button"/> of the mouse over the middle of <paramref name="control"/>, in
    /// the top level that holds the control.
    /// </summary>
    public static void Click(Control control, MouseButton button) {
        TopLevel topLevel = TopLevel.GetTopLevel(control)!;
        Size size = control.Bounds.Size;
        Point middle = control.TranslatePoint(new(size.Width / 2, size.Height / 2), topLevel)!.Value;
        topLevel.MouseDown(middle, button);
        topLevel.MouseUp(middle, button);
        Settle(topLevel);
    }

    /// <summary>
    /// Presses and releases <paramref name="key"/> with <paramref name="modifiers"/> held in
    /// <paramref name="topLevel"/>.
    /// </summary>
    public static void Press(TopLevel topLevel, Key key, RawInputModifiers modifiers) {
        topLevel.KeyPress(key, modifiers, PhysicalKey.None, null);
        topLevel.KeyRelease(key, modifiers, PhysicalKey.None, null);
        Settle(topLevel);
    }

    /// <summary>
    /// Presses <paramref name="key"/> with <paramref name="modifiers"/> held in <paramref name="topLevel"/>, raises the
    /// text input of <paramref name="text"/> as a platform does for a key that types a character, and releases the
    /// key.
    /// </summary>
    public static void PressTyping(TopLevel topLevel, Key key, RawInputModifiers modifiers, string text) {
        topLevel.KeyPress(key, modifiers, PhysicalKey.None, text);
        topLevel.KeyTextInput(text);
        topLevel.KeyRelease(key, modifiers, PhysicalKey.None, text);
        Settle(topLevel);
    }

    /// <summary>
    /// Raises the text input of <paramref name="text"/> in <paramref name="topLevel"/>, as typing it does.
    /// </summary>
    public static void Type(TopLevel topLevel, string text) {
        topLevel.KeyTextInput(text);
        Settle(topLevel);
    }

    /// <summary>
    /// Runs the queued work of the user interface thread and lays <paramref name="topLevel"/> out.
    /// </summary>
    public static void Settle(TopLevel topLevel) {
        Dispatcher.UIThread.RunJobs();
        topLevel.UpdateLayout();
        Dispatcher.UIThread.RunJobs();
    }
}