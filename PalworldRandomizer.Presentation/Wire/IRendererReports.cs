using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// What a renderer reports: the user's acts on its drawn nodes, each with the node it happened on, and every key press,
/// typed text and press of a pointer button in its window, each with whether the renderer canceled the default action
/// of the browser event by the input policy that it followed then. <see cref="ReportReceiver"/> calls one member for
/// each report that passed every check, and the name of the member is the tag of the report. An implementation rejects
/// a report on a node that it does not hold, or that is not of the kind the report is about, and a measurement of
/// entries that the strip does not show in that order, by throwing an <see cref="InvalidDataException"/> before it
/// changes anything.
/// </summary>
public interface IRendererReports {
    /// <summary>
    /// Takes a click on the button or the row of a pop-up list <paramref name="node"/>, or a click on the entry of a
    /// tab strip <paramref name="node"/> that came without a press of the pointer.
    /// </summary>
    void Clicked(int node);

    /// <summary>
    /// Takes a request for the context of the button <paramref name="node"/>, such as by a right-click.
    /// </summary>
    void ContextRequested(int node);

    /// <summary>
    /// Takes an edit of the text box <paramref name="node"/>, which left <paramref name="text"/> in it.
    /// </summary>
    void Edited(int node, string text);

    /// <summary>
    /// Takes the closing of the pop-up <paramref name="node"/>, also when the renderer closed it on its own, such as on
    /// a click outside it.
    /// </summary>
    void PopUpClosed(int node);

    /// <summary>
    /// Takes <paramref name="measurement"/>, what the renderer measured of the tab strip <paramref name="node"/>.
    /// </summary>
    void StripMeasured(int node, MeasuredStrip measurement);

    /// <summary>
    /// Takes a press of <paramref name="button"/> at <paramref name="point"/> in the tab strip <paramref name="node"/>,
    /// which is press number <paramref name="clickCount"/> in a row at that point. A press that a button inside the
    /// strip took does not come here.
    /// </summary>
    void StripPressed(int node, PointerButton button, StripPoint point, int clickCount);

    /// <summary>
    /// Takes a move of the pointer to <paramref name="point"/> in the tab strip <paramref name="node"/>, with whether
    /// the left button is down.
    /// </summary>
    void StripMoved(int node, StripPoint point, bool leftButtonDown);

    /// <summary>
    /// Takes the release of <paramref name="button"/> at <paramref name="point"/> in the tab strip
    /// <paramref name="node"/>.
    /// </summary>
    void StripReleased(int node, PointerButton button, StripPoint point);

    /// <summary>
    /// Takes the loss of the pointer capture that the tab strip <paramref name="node"/> took.
    /// </summary>
    void StripCaptureLost(int node);

    /// <summary>
    /// Takes a press of <paramref name="key"/> with <paramref name="modifiers"/> held.
    /// </summary>
    void KeyPressed(ShellKey key, ShellKeyModifiers modifiers, bool defaultCanceled);

    /// <summary>
    /// Takes the input of text that a key typed.
    /// </summary>
    void TextInput(bool defaultCanceled);

    /// <summary>
    /// Takes a press of <paramref name="button"/> anywhere in the window. A press in a tab strip is reported here and,
    /// after that, by <see cref="StripPressed"/>.
    /// </summary>
    void PointerButtonPressed(PointerButton button, bool defaultCanceled);
}