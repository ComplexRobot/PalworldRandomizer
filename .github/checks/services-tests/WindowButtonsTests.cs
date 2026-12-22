using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Elements.Tree;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Symbols;

namespace ServicesTests;

/// <summary>
/// Tests of the buttons that the app draws for a window without buttons of the system. Each test runs on an instance of
/// its own.
/// </summary>
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class WindowButtonsTests {
    /// <summary>
    /// The names of the buttons in English for the tests.
    /// </summary>
    private const string _english =
        "MinimizeButtonName: Minimize\nMaximizeButtonName: Maximize\nCloseWindowButtonName: Close\n";

    /// <summary>
    /// The code of German.
    /// </summary>
    private const string _germanCode = "de";

    /// <summary>
    /// The names of the buttons in German for the tests.
    /// </summary>
    private const string _german =
        "MinimizeButtonName: Minimieren\nMaximizeButtonName: Maximieren\nCloseWindowButtonName: Schließen\n";

    /// <summary>
    /// The settings that hold the selected language.
    /// </summary>
    private readonly SetupSettings _settings = new();

    /// <summary>
    /// The window that the buttons act on.
    /// </summary>
    private readonly RecordedWindow _window = new();

    /// <summary>
    /// The buttons under test: minimize, maximize and close.
    /// </summary>
    private readonly List<ButtonElement> _buttons;

    /// <summary>
    /// Builds the buttons on the test texts, in English.
    /// </summary>
    public WindowButtonsTests() {
        LocalizedTexts texts = new(new Texts(_settings,
            new Dictionary<string, string> { ["en"] = _english, [_germanCode] = _german }));
        _buttons = [.. new WindowButtons(_window, texts, new SymbolCharacters()).Row.Children.Cast<ButtonElement>()];
    }

    /// <summary>
    /// The buttons have a name in the selected language, which follows another language.
    /// </summary>
    [Test]
    public void TheNamesFollowTheLanguage() {
        Assert.That(_buttons.Select(static button => button.AccessibleName),
            Is.EqualTo((List<string>)["Minimize", "Maximize", "Close"]));
        _settings.Language = _germanCode;
        Assert.That(_buttons.Select(static button => button.AccessibleName),
            Is.EqualTo((List<string>)["Minimieren", "Maximieren", "Schließen"]));
    }

    /// <summary>
    /// The maximize button maximizes a normal window and makes a maximized one normal.
    /// </summary>
    [Test]
    public void TheMaximizeButtonSwitchesTheWindow() {
        _buttons[1].Activate();
        Assert.That(_window.IsMaximized, Is.True);
        _buttons[1].Activate();
        Assert.That(_window.IsMaximized, Is.False);
    }

    /// <summary>
    /// The minimize button minimizes the window, and the close button closes it.
    /// </summary>
    [Test]
    public void TheOtherButtonsMinimizeAndClose() {
        _buttons[0].Activate();
        Assert.That(_window.Calls, Is.EqualTo((List<string>)[nameof(IHostWindow.Minimize)]));
        _buttons[2].Activate();
        Assert.That(_window.Calls,
            Is.EqualTo((List<string>)[nameof(IHostWindow.Minimize), nameof(IHostWindow.Close)]));
    }
}