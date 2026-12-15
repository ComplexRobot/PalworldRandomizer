using PalworldRandomizer.Core.Localization;

namespace PalworldRandomizer.Presentation.Localization;

/// <summary>
/// The core's interface texts for a UI: their lookup, and their change of language as a plain event of its own.
/// </summary>
public sealed class LocalizedTexts : ILocalizedTexts {
    /// <summary>
    /// The core's texts that the lookups go to.
    /// </summary>
    private readonly ITexts texts;

    /// <summary>
    /// Looks the texts up in <paramref name="texts"/> and raises <see cref="LanguageChanged"/> each time their
    /// language changes.
    /// </summary>
    public LocalizedTexts(ITexts texts) {
        this.texts = texts;
        texts.LanguageChanged += (_, _) => LanguageChanged?.Invoke(this, EventArgs.Empty);
    }

    /// <inheritdoc/>
    public event EventHandler? LanguageChanged;

    /// <inheritdoc/>
    public string this[string key] => texts[key];
}