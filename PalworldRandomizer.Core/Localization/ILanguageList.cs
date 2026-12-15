namespace PalworldRandomizer.Core.Localization;

/// <summary>
/// The languages that the language selector offers.
/// </summary>
public interface ILanguageList {
    /// <summary>
    /// Reads every language of <c>Metadata/Languages.yml</c>, in the order of the file.
    /// </summary>
    IReadOnlyList<LanguageChoice> Read();
}