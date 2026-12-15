using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Strip;

namespace ServicesTests;

/// <summary>
/// Tests of the app that the start builds, read with no UI: its window by walking the tree, and its shell input and
/// error report by what they change in that tree.
/// </summary>
public sealed class StartedWindowTests {
    /// <summary>
    /// A start with no settings files gives a window whose tree holds the tab strip with the language button, the New
    /// Tab page's content and, once a toast is raised, that toast.
    /// </summary>
    [Test]
    public void TheStartedWindowHoldsTheHeaderThePageAndAToast() {
        StartedApp started = Start();
        started.Toasts.Show(new("Saved", "The file was saved.", true));
        List<Element> elements = [.. Descendants(started.Window)];
        StripElement strip = elements.OfType<StripElement>().Single();
        ButtonElement languageButton = elements.OfType<ButtonElement>().Single(button =>
            Descendants(button).OfType<PictureElement>().Any(picture => picture.Role == ElementRole.Flag));
        ContainerElement pageColumn = elements.OfType<ContainerElement>()
            .Single(container => container.Role == ElementRole.PageColumn);
        ContainerElement toast = elements.OfType<ContainerElement>()
            .Single(container => container.Role == ElementRole.Toast);
        Assert.That(started.Window.Title, Is.EqualTo("Palworld Randomizer"));
        Assert.That(Descendants(strip), Does.Contain(languageButton));
        Assert.That(Descendants(pageColumn).OfType<TextBoxElement>().Single().Placeholder, Is.EqualTo("Search pages"));
        Assert.That(Descendants(toast).OfType<TextElement>().Select(text => text.Text),
            Is.EqualTo((List<string>)["Saved", "The file was saved.", "×"]));
    }

    /// <summary>
    /// Ctrl+T handed to the started app's shell input adds a tab to the tab strip of the started window.
    /// </summary>
    [Test]
    public void TheShellInputActsOnTheStartedWindow() {
        StartedApp started = Start();
        ITabStrip strip = Descendants(started.Window).OfType<StripElement>().Single().Strip;
        int tabs = strip.Entries.Count(entry => entry.Kind == StripEntryKind.Tab);
        Assert.That(started.ShellInput.HandleKey(ShellKey.LetterT, ShellKeyModifiers.Control), Is.True);
        Assert.That(strip.Entries.Count(entry => entry.Kind == StripEntryKind.Tab), Is.EqualTo(tabs + 1));
    }

    /// <summary>
    /// An exception handed to the started app's error report shows its message in a toast of the started window.
    /// </summary>
    [Test]
    public void TheErrorReportShowsAToastInTheStartedWindow() {
        StartedApp started = Start();
        started.ErrorReport.Report(new InvalidOperationException("The test failed on purpose."));
        Assert.That(Descendants(started.Window).OfType<ContainerElement>()
            .Where(container => container.Role == ElementRole.Toast)
            .SelectMany(toast => Descendants(toast).OfType<TextElement>())
            .Select(text => text.Text), Does.Contain("The test failed on purpose."));
    }

    /// <summary>
    /// Starts the app with no settings files and an error log that drops each entry.
    /// </summary>
    private static StartedApp Start() => new AppStart().Start(new EmptySettingsStorage(), new IgnoredErrorLog());

    /// <summary>
    /// <paramref name="element"/> and every element below it, each before the elements below it. The walk goes
    /// through the content of windows and buttons, the children of containers and the leading and trailing elements of
    /// strips.
    /// </summary>
    private static IEnumerable<Element> Descendants(Element element) =>
        Children(element).SelectMany(Descendants).Prepend(element);

    /// <summary>
    /// The elements right below <paramref name="element"/>.
    /// </summary>
    private static IEnumerable<Element> Children(Element element) => element switch {
        WindowElement window => [window.Content],
        ContainerElement container => container.Children,
        StripElement strip => [strip.Leading, strip.Trailing],
        ButtonElement button => [button.Content],
        _ => [],
    };

    /// <summary>
    /// A settings storage in which no settings file was ever written.
    /// </summary>
    private sealed class EmptySettingsStorage : ISettingsStorage {
        /// <inheritdoc/>
        public string? Read(string name) => null;

        /// <inheritdoc/>
        public void Write(string name, string text) { }
    }

    /// <summary>
    /// An error log that drops each entry.
    /// </summary>
    private sealed class IgnoredErrorLog : IErrorLog {
        /// <inheritdoc/>
        public void Append(string entry) { }
    }
}