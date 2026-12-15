using System.Windows.Input;
using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The gear of the header bar, which opens the Settings page.
/// </summary>
internal static class SettingsButton {
    /// <summary>
    /// The style class of the gear.
    /// </summary>
    private const string ButtonClass = "settings-button";

    /// <summary>
    /// A button without a frame that shows the Settings symbol of <paramref name="symbols"/> and runs
    /// <paramref name="openSettings"/> on a click.
    /// </summary>
    public static Gtk.Button Build(ICommand openSettings, ISymbolCharacters symbols) {
        var gear = Gtk.Button.NewWithLabel(symbols.Settings);
        gear.SetHasFrame(false);
        gear.AddCssClass(ButtonClass);
        gear.OnClicked += (_, _) => openSettings.Execute(null);
        return gear;
    }
}