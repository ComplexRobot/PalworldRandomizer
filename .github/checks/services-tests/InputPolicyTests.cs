using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// Tests of the policy that the shell input publishes: it names exactly the key presses and pointer buttons that the
/// shell input takes at that moment, holds its rule for text, and is published again when it changes and only then.
/// </summary>
public sealed class InputPolicyTests {
    /// <summary>
    /// The number of the combinations of the modifier keys Control, Shift, Alt and Command.
    /// </summary>
    private const int _modifierCombinations = 16;

    /// <summary>
    /// The policy names a key with modifiers exactly when the shell input takes it, for every key with every
    /// combination of modifiers, and a pointer button exactly when the shell input runs a command for it.
    /// </summary>
    /// <param name="system">The system whose keys the shell input takes.</param>
    /// <param name="listOpen">Whether a pop-up list is open.</param>
    /// <param name="hasHistory">Whether the selected tab's page can go back and forward.</param>
    [Test]
    public void ThePolicyNamesExactlyWhatTheShellInputTakes([Values] ShortcutSystem system, [Values] bool listOpen,
        [Values] bool hasHistory) {
        List<KeyPress> presses = [.. Enum.GetValues<ShellKey>().SelectMany(static key =>
            Enumerable.Range(0, _modifierCombinations)
                .Select(modifiers => new KeyPress(key, (ShellKeyModifiers)modifiers)))];
        List<KeyPress> taken = [.. presses.Where(press =>
            NewInput(system, listOpen, hasHistory).HandleKey(press.Key, press.Modifiers))];
        List<PointerButton> takenButtons = [.. Enum.GetValues<PointerButton>()
            .Where(button => NewInput(system, listOpen, hasHistory).HandleButton(button))];
        InputPolicy policy = NewInput(system, listOpen, hasHistory).Policy;
        Assert.That(policy.KeyPresses, Is.EquivalentTo(taken));
        Assert.That(policy.PointerButtons, Is.EquivalentTo(takenButtons));
    }

    /// <summary>
    /// New tab takes Command on macOS and Control elsewhere, and the policy of each system names only its own.
    /// </summary>
    /// <param name="system">The system.</param>
    /// <param name="modifier">The modifier key that the system takes with T.</param>
    [TestCase(ShortcutSystem.MacOS, ShellKeyModifiers.Command)]
    [TestCase(ShortcutSystem.WindowsAndLinux, ShellKeyModifiers.Control)]
    public void NewTabTakesTheModifierOfItsSystem(ShortcutSystem system, ShellKeyModifiers modifier) {
        IEnumerable<ShellKeyModifiers> modifiers = NewInput(system, false, false).Policy.KeyPresses
            .Where(static press => press.Key == ShellKey.LetterT).Select(static press => press.Modifiers);
        List<ShellKeyModifiers> expected = [modifier, modifier | ShellKeyModifiers.Shift];
        Assert.That(modifiers, Is.EquivalentTo(expected));
    }

    /// <summary>
    /// The rule for text of the policy drops exactly the text that the shell input drops after a key that it does not
    /// take, for every combination of modifiers.
    /// </summary>
    /// <param name="system">The system whose keys the shell input takes.</param>
    [Test]
    public void TheRuleForTextDropsWhatTheShellInputDrops([Values] ShortcutSystem system) {
        ShellInput input = NewInput(system, false, false);
        Enumerable.Range(0, _modifierCombinations).Select(static number => (ShellKeyModifiers)number).ToList()
            .ForEach(modifiers => {
                Assert.That(input.HandleKey(ShellKey.Other, modifiers), Is.False);
                Assert.That(input.HandleTextInput(), Is.EqualTo(
                    (modifiers & input.Policy.TextDroppingModifiers) != ShellKeyModifiers.None
                    && (modifiers & input.Policy.TextKeepingModifiers) == ShellKeyModifiers.None), $"{modifiers}");
            });
    }

    /// <summary>
    /// The policy names the back button while the page of the selected tab can go back. It is published again when that
    /// changes by a move in the history, by another selected tab and by another page in the selected tab, and not when
    /// a tab opens that takes the same keys.
    /// </summary>
    [Test]
    public void ThePolicyFollowsTheHistoryOfTheSelectedTab() {
        ShellViewModel shell = EnglishShell.New();
        ShellInput input = new(shell, [], ShortcutSystem.WindowsAndLinux);
        List<bool> published = [];
        input.PolicyChanged += (_, _) => published.Add(input.Policy.PointerButtons.Contains(PointerButton.Back));
        shell.NewTabCommand.Execute(null);
        Assert.That(published, Is.Empty);
        shell.SelectedTab.Page.History.Add(new("Second"));
        Assert.That(published, Is.EqualTo((List<bool>)[true]));
        shell.SelectPreviousTabCommand.Execute(null);
        Assert.That(published, Is.EqualTo((List<bool>)[true, false]));
        shell.SelectNextTabCommand.Execute(null);
        Assert.That(published, Is.EqualTo((List<bool>)[true, false, true]));
        ((TabViewModel)shell.SelectedTab).Page = ((TabViewModel)EnglishShell.New().SelectedTab).Page;
        Assert.That(published, Is.EqualTo((List<bool>)[true, false, true, false]));
    }

    /// <summary>
    /// The policy names Escape while a pop-up list is open, and is published again when the list opens and closes.
    /// </summary>
    [Test]
    public void ThePolicyFollowsThePopUpLists() {
        PopUpListElement list = NewList();
        ShellInput input = new(EnglishShell.New(), [list], ShortcutSystem.WindowsAndLinux);
        List<bool> published = [];
        input.PolicyChanged += (_, _) => published.Add(input.Policy.KeyPresses
            .Contains(new(ShellKey.Escape, ShellKeyModifiers.None)));
        list.Open();
        list.FocusNextRow();
        list.Close();
        Assert.That(published, Is.EqualTo((List<bool>)[true, false]));
    }

    /// <summary>
    /// The shell input of a new shell on <paramref name="system"/> with one pop-up list, which is open when
    /// <paramref name="listOpen"/> is true. The page of its tab stands on the middle one of three history entries when
    /// <paramref name="hasHistory"/> is true.
    /// </summary>
    private static ShellInput NewInput(ShortcutSystem system, bool listOpen, bool hasHistory) {
        ShellViewModel shell = EnglishShell.New();

        if (hasHistory) {
            INavigationHistory history = shell.SelectedTab.Page.History;
            history.Add(new("Second"));
            history.Add(new("Third"));
            history.GoBackCommand.Execute(null);
        }

        PopUpListElement list = NewList();

        if (listOpen) {
            list.Open();
        }

        return new(shell, [list], system);
    }

    /// <summary>
    /// A closed pop-up list with two rows.
    /// </summary>
    private static PopUpListElement NewList() => new(static _ => { }) {
        Items = [new TextElement { Text = "First" }, new TextElement { Text = "Second" }],
    };
}