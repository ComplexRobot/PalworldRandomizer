using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Presentation.Wire;

namespace ServicesTests;

/// <summary>
/// The C# half of the round trips of the messages between presentation and the TypeScript renderer, through the
/// folder that the environment variable WIRE_EXCHANGE names. The first test writes updates and decisions for the
/// TypeScript tests of the renderer to read, and the second reads the reports and queries that those tests wrote, so
/// that a field, tag or name that one language writes and the other does not read fails one of the two. The script
/// wire_round_trips.sh runs them in that order around the TypeScript tests, and the job Services tests leaves out
/// their category.
/// </summary>
[Category(_category)]
public sealed class WireExchangeTests {
    /// <summary>
    /// The category of these tests, which run only with the TypeScript tests between them.
    /// </summary>
    private const string _category = "WireExchange";

    /// <summary>
    /// The environment variable that names the folder of the exchanged messages.
    /// </summary>
    private const string _folderVariable = "WIRE_EXCHANGE";

    /// <summary>
    /// The file of the updates for the renderer, one message a line.
    /// </summary>
    private const string _updatesFile = "updates.jsonl";

    /// <summary>
    /// The file of the decisions for the renderer, one message a line.
    /// </summary>
    private const string _decisionsFile = "decisions.jsonl";

    /// <summary>
    /// The file of the reports that the renderer wrote, one message a line.
    /// </summary>
    private const string _reportsFile = "reports.jsonl";

    /// <summary>
    /// The file of the queries that the renderer wrote, one message a line.
    /// </summary>
    private const string _queriesFile = "queries.jsonl";

    /// <summary>
    /// The line break between the messages of a file.
    /// </summary>
    private const char _lineBreak = '\n';

    /// <summary>
    /// The query about the text input after a key, which the decisions for the renderer answer.
    /// </summary>
    private const string _textInputQuery = """{"Kind":"Query","Version":1,"Query":{"Kind":"TextInput"}}""";

    /// <summary>
    /// The decision to cancel the default action.
    /// </summary>
    private const string _cancel = """{"Kind":"Decision","Version":1,"CancelsDefault":true}""";

    /// <summary>
    /// English texts for the shell.
    /// </summary>
    private const string _english = "WindowTitle: Palworld Randomizer\nNewTabPageName: New Tab\n"
        + "SettingsPageName: Settings\nDesktopBuild: Desktop\n";

    /// <summary>
    /// The version of the build that the shell shows.
    /// </summary>
    private const string _version = "1.2.3";

    /// <summary>
    /// Writes four updates, the first draw of a window with a tab strip, the new tab after a press on the plus, a page
    /// change and a node of every role, direction and alignment, and a decision of each answer to a query.
    /// </summary>
    [Test]
    public void WritesUpdatesAndDecisionsForTheRenderer() {
        UpdateWriter writer = new();
        List<Action<UpdateWriter>> writes = [WriteFirstDraw, WriteNewTab, WritePageChange, WriteEveryName];
        WriteMessages(_updatesFile, [
            .. writes.Select(write => {
                write(writer);
                return writer.Take();
            }),
        ]);
        WriteMessages(_decisionsFile, [
            QueryAnswerer.Answer(_textInputQuery, new FixedInput(true)),
            QueryAnswerer.Answer(_textInputQuery, new FixedInput(false)),
        ]);
    }

    /// <summary>
    /// The reports that the renderer wrote reach a real tab strip: the measurement, made of the entries of the first
    /// draw, and a press on the plus there open and select one new tab, and every kind of report arrives. The first
    /// report sent again is stale. The queries reach a real shell input: Control+T opens another tab and cancels the
    /// default action, the text after it is dropped, and every key, modifier and pointer button arrives.
    /// </summary>
    [Test]
    public void TakesTheReportsAndQueriesOfTheRenderer() {
        ShellViewModel shell = NewShell();
        ShellReports reports = new(shell.TabStrip);
        ReportReceiver receiver = new();
        List<string> reportMessages = ReadMessages(_reportsFile);
        reportMessages.ForEach(message => receiver.Receive(message, reports));
        Assert.That(reports.Calls.Distinct(),
            Is.EquivalentTo(typeof(IRendererReports).GetMethods().Select(static method => method.Name)));
        Assert.That(shell.Entries.OfType<ITabViewModel>().Count(), Is.EqualTo(2));
        Assert.That(shell.SelectedTab, Is.SameAs(shell.Entries[1]));
        Assert.Throws<InvalidDataException>(() => receiver.Receive(reportMessages[0], reports));
        NotedInput input = new(new ShellInput(shell, [], ShortcutSystem.WindowsAndLinux));
        List<string> decisions = [.. ReadMessages(_queriesFile).Select(query => QueryAnswerer.Answer(query, input))];
        Assert.That(decisions.Take(2), Is.EqualTo((List<string>)[_cancel, _cancel]));
        Assert.That(shell.Entries.OfType<ITabViewModel>().Count(), Is.EqualTo(3));
        Assert.That(input.Keys, Is.EquivalentTo(Enum.GetValues<ShellKey>()));
        Assert.That(input.Modifiers, Is.EqualTo(Enum.GetValues<ShellKeyModifiers>()
            .Aggregate(ShellKeyModifiers.None, static (all, modifier) => all | modifier)));
        Assert.That(input.Buttons, Is.EquivalentTo(Enum.GetValues<PointerButton>()));
    }

    /// <summary>
    /// Writes the first draw: a window whose column holds a tab strip with one tab and the plus, and a page column
    /// with a heading and a menu button whose pop-up holds a list of one row.
    /// </summary>
    private static void WriteFirstDraw(UpdateWriter writer) {
        writer.MakeText(Nodes.TabTitle, ElementRole.Plain);
        writer.SetText(Nodes.TabTitle, "Tab <b>one</b>");
        writer.MakeStripEntry(Nodes.TabEntry, Nodes.TabTitle);
        writer.MakeSymbol(Nodes.PlusSymbol, ElementRole.SmallSymbol);
        writer.SetCharacter(Nodes.PlusSymbol, "+");
        writer.MakeStripEntry(Nodes.PlusEntry, Nodes.PlusSymbol);
        writer.MakePicture(Nodes.AppIcon, ElementRole.AppIcon);
        writer.SetPicture(Nodes.AppIcon, "AppIcon.png");
        writer.MakeTextBox(Nodes.Search, ElementRole.Plain);
        writer.SetBoxText(Nodes.Search, "");
        writer.SetPlaceholder(Nodes.Search, "Search");
        writer.MakeStrip(Nodes.Strip, Nodes.AppIcon, Nodes.Search);
        writer.SetEntries(Nodes.Strip, [Nodes.TabEntry, Nodes.PlusEntry]);
        writer.SetSelected(Nodes.TabEntry, true);
        writer.SetSelected(Nodes.PlusEntry, false);
        writer.SetPlaces(Nodes.Strip, [new(Nodes.TabEntry, 40, 0, 100, 36), new(Nodes.PlusEntry, 140, 0, 100, 36)],
            36, 540);
        writer.MakeSymbol(Nodes.MenuSymbol, ElementRole.LargeSymbol);
        writer.SetCharacter(Nodes.MenuSymbol, "\u2261");
        writer.MakeButton(Nodes.MenuButton, ElementRole.FlatButton, Nodes.MenuSymbol, true);
        writer.MakeText(Nodes.LanguageText, ElementRole.Plain);
        writer.SetText(Nodes.LanguageText, "English");
        writer.MakeListRow(Nodes.LanguageRow, Nodes.LanguageText);
        writer.MakePopUpList(Nodes.LanguageList, ElementRole.Plain);
        writer.SetRows(Nodes.LanguageList, [Nodes.LanguageRow]);
        writer.MakePopUp(Nodes.LanguagePopUp, Nodes.MenuButton, Nodes.LanguageList, PopUpAlignment.Right);
        writer.SetOpen(Nodes.LanguagePopUp, false);
        writer.MakeContainer(Nodes.MenuLayers, ElementRole.Plain, ContainerDirection.Layers, false);
        writer.SetChildren(Nodes.MenuLayers, [(Nodes.MenuButton, false), (Nodes.LanguagePopUp, false)]);
        writer.MakeText(Nodes.PageHeading, ElementRole.Heading);
        writer.SetText(Nodes.PageHeading, "New Tab");
        writer.MakeContainer(Nodes.PageColumn, ElementRole.PageColumn, ContainerDirection.Vertical, true);
        writer.SetChildren(Nodes.PageColumn, [(Nodes.PageHeading, false), (Nodes.MenuLayers, false)]);
        writer.MakeContainer(Nodes.WindowColumn, ElementRole.Plain, ContainerDirection.Vertical, false);
        writer.SetChildren(Nodes.WindowColumn, [(Nodes.Strip, false), (Nodes.PageColumn, true)]);
        writer.MakeWindow(Nodes.Window, Nodes.WindowColumn);
        writer.SetTitle(Nodes.Window, "Palworld Randomizer");
        writer.SetShown(Nodes.LanguageList, false);
        writer.SetEnabled(Nodes.MenuButton, true);
    }

    /// <summary>
    /// Writes the new tab that a press on the plus opens: its title and entry between the first tab and the plus, and
    /// the selection moved to it. The entries of the first tab and the plus stay as they were drawn.
    /// </summary>
    private static void WriteNewTab(UpdateWriter writer) {
        writer.MakeText(Nodes.NewTabTitle, ElementRole.Plain);
        writer.SetText(Nodes.NewTabTitle, "New Tab");
        writer.MakeStripEntry(Nodes.NewTabEntry, Nodes.NewTabTitle);
        writer.SetEntries(Nodes.Strip, [Nodes.TabEntry, Nodes.NewTabEntry, Nodes.PlusEntry]);
        writer.SetSelected(Nodes.TabEntry, false);
        writer.SetSelected(Nodes.NewTabEntry, true);
        writer.SetSelected(Nodes.PlusEntry, false);
    }

    /// <summary>
    /// Writes a page change: the page column shows a new heading in place of the old one, which is discarded, the
    /// keyboard focus moves to the menu button and the strip captures the pointer for a drag.
    /// </summary>
    private static void WritePageChange(UpdateWriter writer) {
        writer.MakeText(Nodes.SettingsHeading, ElementRole.Heading);
        writer.SetText(Nodes.SettingsHeading, "Settings");
        writer.SetChildren(Nodes.PageColumn, [(Nodes.SettingsHeading, false), (Nodes.MenuLayers, false)]);
        writer.Discard([Nodes.PageHeading]);
        writer.Focus(Nodes.MenuButton);
        writer.CapturePointer(Nodes.Strip);
    }

    /// <summary>
    /// Writes a text of every role, a container of every direction and a pop-up of every alignment, under the menu
    /// button, with new nodes from <see cref="Nodes.FirstOfEveryName"/> up.
    /// </summary>
    private static void WriteEveryName(UpdateWriter writer) {
        int node = Nodes.FirstOfEveryName;
        Enum.GetValues<ElementRole>().ToList().ForEach(role => writer.MakeText(node++, role));
        Enum.GetValues<ContainerDirection>().ToList()
            .ForEach(direction => writer.MakeContainer(node++, ElementRole.Plain, direction, false));
        Enum.GetValues<PopUpAlignment>().ToList().ForEach(alignment => {
            int list = node++;
            writer.MakePopUpList(list, ElementRole.Plain);
            writer.MakePopUp(node++, Nodes.MenuButton, list, alignment);
        });
    }

    /// <summary>
    /// A shell with one tab on the English texts.
    /// </summary>
    private static ShellViewModel NewShell() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, new Dictionary<string, string> { ["en"] = _english }));
        return new(texts, new LanguageSelectorViewModel(settings, new LanguageList()), TimeProvider.System, _version,
            BuildKind.Desktop);
    }

    /// <summary>
    /// The path of <paramref name="file"/> in the folder of the exchanged messages, which must be named.
    /// </summary>
    private static string ExchangePath(string file) {
        string folder = Environment.GetEnvironmentVariable(_folderVariable) ?? "";
        Assert.That(folder, Is.Not.Empty,
            $"{_folderVariable} names no folder. Run these tests with .github/checks/wire_round_trips.sh.");
        return Path.Combine(folder, file);
    }

    /// <summary>
    /// Writes <paramref name="messages"/> into <paramref name="file"/> of the exchange, one a line.
    /// </summary>
    private static void WriteMessages(string file, IReadOnlyList<string> messages) =>
        File.WriteAllText(ExchangePath(file), string.Join(_lineBreak, messages));

    /// <summary>
    /// The messages in <paramref name="file"/> of the exchange, one a line, which must hold at least one.
    /// </summary>
    private static List<string> ReadMessages(string file) {
        List<string> messages = [.. File.ReadAllText(ExchangePath(file)).Split(_lineBreak)
            .Where(static line => line.Length > 0)];
        Assert.That(messages, Is.Not.Empty, file);
        return messages;
    }

    /// <summary>
    /// The nodes of the updates for the renderer, numbered from 1 up in the order in which the updates make them.
    /// </summary>
    private static class Nodes {
        /// <summary>
        /// The title of the first tab.
        /// </summary>
        public const int TabTitle = 1;

        /// <summary>
        /// The strip entry of the first tab.
        /// </summary>
        public const int TabEntry = 2;

        /// <summary>
        /// The symbol of the plus.
        /// </summary>
        public const int PlusSymbol = 3;

        /// <summary>
        /// The strip entry of the plus.
        /// </summary>
        public const int PlusEntry = 4;

        /// <summary>
        /// The app icon before the first tab.
        /// </summary>
        public const int AppIcon = 5;

        /// <summary>
        /// The search box at the right end of the strip's first row.
        /// </summary>
        public const int Search = 6;

        /// <summary>
        /// The tab strip.
        /// </summary>
        public const int Strip = 7;

        /// <summary>
        /// The symbol of the menu button.
        /// </summary>
        public const int MenuSymbol = 8;

        /// <summary>
        /// The menu button.
        /// </summary>
        public const int MenuButton = 9;

        /// <summary>
        /// The text of the language row.
        /// </summary>
        public const int LanguageText = 10;

        /// <summary>
        /// The language row.
        /// </summary>
        public const int LanguageRow = 11;

        /// <summary>
        /// The list of the menu button's pop-up.
        /// </summary>
        public const int LanguageList = 12;

        /// <summary>
        /// The pop-up of the menu button.
        /// </summary>
        public const int LanguagePopUp = 13;

        /// <summary>
        /// The layers of the menu button and its pop-up.
        /// </summary>
        public const int MenuLayers = 14;

        /// <summary>
        /// The heading of the first page.
        /// </summary>
        public const int PageHeading = 15;

        /// <summary>
        /// The page column.
        /// </summary>
        public const int PageColumn = 16;

        /// <summary>
        /// The column of the window, the strip above the page.
        /// </summary>
        public const int WindowColumn = 17;

        /// <summary>
        /// The window.
        /// </summary>
        public const int Window = 18;

        /// <summary>
        /// The title of the new tab.
        /// </summary>
        public const int NewTabTitle = 19;

        /// <summary>
        /// The strip entry of the new tab.
        /// </summary>
        public const int NewTabEntry = 20;

        /// <summary>
        /// The heading of the page after the page change.
        /// </summary>
        public const int SettingsHeading = 21;

        /// <summary>
        /// The first node of the update with every role, direction and alignment.
        /// </summary>
        public const int FirstOfEveryName = 22;
    }

    /// <summary>
    /// Reports that hand the acts on the tab strip of the first draw to a real tab strip, and note the name of the
    /// member of each report. A report on another strip, and a measurement of other entries than those of the first
    /// draw, is rejected.
    /// </summary>
    /// <param name="strip">The tab strip that takes the acts on the drawn strip.</param>
    private sealed class ShellReports(ITabStrip strip) : IRendererReports {
        /// <summary>
        /// The drawn entries of the strip in the first draw, the first tab and the plus.
        /// </summary>
        private static readonly int[] _drawnEntries = [Nodes.TabEntry, Nodes.PlusEntry];

        /// <summary>
        /// The name of the member of each report, in their order.
        /// </summary>
        public List<string> Calls { get; } = [];

        /// <inheritdoc/>
        public void Clicked(int node) => Calls.Add(nameof(Clicked));

        /// <inheritdoc/>
        public void ContextRequested(int node) => Calls.Add(nameof(ContextRequested));

        /// <inheritdoc/>
        public void Edited(int node, string text) => Calls.Add(nameof(Edited));

        /// <inheritdoc/>
        public void PopUpClosed(int node) => Calls.Add(nameof(PopUpClosed));

        /// <inheritdoc/>
        public void StripMeasured(int node, MeasuredStrip measurement) {
            RequireStrip(node);

            if (!measurement.Entries.Select(static entry => entry.Node).SequenceEqual(_drawnEntries)) {
                throw new InvalidDataException("The measurement is of other entries than the strip shows");
            }

            Calls.Add(nameof(StripMeasured));
            strip.Measure(new(measurement.Width,
                [.. measurement.Entries.Select(static entry => new EntrySize(entry.Width, entry.Height))],
                measurement.WindowButtonsLeft, measurement.WindowButtonsRight, measurement.LeadingWidth,
                measurement.TrailingWidth));
        }

        /// <inheritdoc/>
        public void StripPressed(int node, PointerButton button, StripPoint point, int clickCount) {
            RequireStrip(node);
            Calls.Add(nameof(StripPressed));
            strip.Press(button, point, clickCount);
        }

        /// <inheritdoc/>
        public void StripMoved(int node, StripPoint point, bool leftButtonDown) {
            RequireStrip(node);
            Calls.Add(nameof(StripMoved));
            strip.Move(point, leftButtonDown);
        }

        /// <inheritdoc/>
        public void StripReleased(int node, PointerButton button, StripPoint point) {
            RequireStrip(node);
            Calls.Add(nameof(StripReleased));
            strip.Release(button, point);
        }

        /// <inheritdoc/>
        public void StripCaptureLost(int node) {
            RequireStrip(node);
            Calls.Add(nameof(StripCaptureLost));
            strip.LoseCapture();
        }

        /// <summary>
        /// Rejects <paramref name="node"/> unless it is the drawn strip.
        /// </summary>
        private static void RequireStrip(int node) {
            if (node != Nodes.Strip) {
                throw new InvalidDataException($"Node {node} is no tab strip");
            }
        }
    }

    /// <summary>
    /// A shell input that hands each call on to another and notes each key, modifier and pointer button.
    /// </summary>
    /// <param name="input">The shell input that answers each call.</param>
    private sealed class NotedInput(IShellInput input) : IShellInput {
        /// <summary>
        /// The keys pressed.
        /// </summary>
        public HashSet<ShellKey> Keys { get; } = [];

        /// <summary>
        /// The modifier keys held with any key.
        /// </summary>
        public ShellKeyModifiers Modifiers { get; private set; }

        /// <summary>
        /// The pointer buttons pressed.
        /// </summary>
        public HashSet<PointerButton> Buttons { get; } = [];

        /// <inheritdoc/>
        public bool HandleKey(ShellKey key, ShellKeyModifiers modifiers) {
            Keys.Add(key);
            Modifiers |= modifiers;
            return input.HandleKey(key, modifiers);
        }

        /// <inheritdoc/>
        public bool HandleTextInput() => input.HandleTextInput();

        /// <inheritdoc/>
        public bool HandleButton(PointerButton button) {
            Buttons.Add(button);
            return input.HandleButton(button);
        }
    }

    /// <summary>
    /// A shell input that gives the same answer to each call.
    /// </summary>
    /// <param name="answer">The answer to each call.</param>
    private sealed class FixedInput(bool answer) : IShellInput {
        /// <inheritdoc/>
        public bool HandleKey(ShellKey key, ShellKeyModifiers modifiers) => answer;

        /// <inheritdoc/>
        public bool HandleTextInput() => answer;

        /// <inheritdoc/>
        public bool HandleButton(PointerButton button) => answer;
    }
}