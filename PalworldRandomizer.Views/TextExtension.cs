using System.ComponentModel;
using Avalonia;
using Avalonia.Data;
using Avalonia.Markup.Xaml;
using PalworldRandomizer.Presentation.Localization;

namespace PalworldRandomizer.Views;

/// <summary>
/// <c>{views:Text Key}</c>: a binding to the text of <paramref name="key"/> that follows the selected language.
/// </summary>
public sealed class TextExtension(string key) : MarkupExtension {
    /// <summary>
    /// The resource key under which <see cref="App"/> keeps the texts that <see cref="BindingSource"/> returns.
    /// </summary>
    public const string TextsResource = "Texts";

    /// <summary>
    /// The property name of the indexer, sent in the change notice. Avalonia refreshes a binding to an indexer only
    /// for a notice under this name.
    /// </summary>
    private const string IndexerName = "Item";

    /// <summary>
    /// <paramref name="texts"/> as the source of the text bindings: texts that look up and report a change of
    /// language through <paramref name="texts"/>, and also raise Avalonia's change notice of the indexer.
    /// </summary>
    public static ILocalizedTexts BindingSource(ILocalizedTexts texts) => new NotifyingTexts(texts);

    /// <summary>
    /// A one-way binding to the indexer of the texts that the application keeps under <see cref="TextsResource"/>.
    /// </summary>
    public override object ProvideValue(IServiceProvider serviceProvider) =>
        new Binding($"[{key}]") { Source = Application.Current!.Resources[TextsResource], Mode = BindingMode.OneWay };

    /// <summary>
    /// Texts that pass the lookup and the handlers of <see cref="ILocalizedTexts.LanguageChanged"/> on to the texts
    /// they wrap, and raise <see cref="INotifyPropertyChanged.PropertyChanged"/> for the indexer each time the language
    /// changes.
    /// </summary>
    private sealed class NotifyingTexts : ILocalizedTexts, INotifyPropertyChanged {
        /// <summary>
        /// The wrapped texts.
        /// </summary>
        private readonly ILocalizedTexts texts;

        /// <summary>
        /// Wraps <paramref name="texts"/> and raises <see cref="PropertyChanged"/> on each of their changes of
        /// language.
        /// </summary>
        public NotifyingTexts(ILocalizedTexts texts) {
            this.texts = texts;
            texts.LanguageChanged += (_, _) => PropertyChanged?.Invoke(this, new(IndexerName));
        }

        /// <inheritdoc/>
        public event PropertyChangedEventHandler? PropertyChanged;

        /// <inheritdoc/>
        public event EventHandler? LanguageChanged {
            add => texts.LanguageChanged += value;
            remove => texts.LanguageChanged -= value;
        }

        /// <inheritdoc/>
        public string this[string key] => texts[key];
    }
}