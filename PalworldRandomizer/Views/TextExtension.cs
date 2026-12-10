using Avalonia;
using Avalonia.Data;
using Avalonia.Markup.Xaml;
using PalworldRandomizer.Localization;

namespace PalworldRandomizer.Views;

/// <summary>
/// <c>{views:Text Key}</c>: a binding to the text of <paramref name="key"/> that follows the selected language.
/// </summary>
public sealed class TextExtension(string key) : MarkupExtension {
    /// <summary>
    /// The resource key under which <see cref="App"/> keeps the <see cref="ITexts"/>.
    /// </summary>
    public const string TextsResource = "Texts";

    /// <summary>
    /// A one-way binding to the indexer of the application's <see cref="ITexts"/>.
    /// </summary>
    public override object ProvideValue(IServiceProvider serviceProvider) =>
        new Binding($"[{key}]") { Source = Application.Current!.Resources[TextsResource], Mode = BindingMode.OneWay };
}