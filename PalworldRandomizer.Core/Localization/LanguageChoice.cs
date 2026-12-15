namespace PalworldRandomizer.Core.Localization;

/// <summary>
/// One language that the language selector offers.
/// </summary>
public sealed class LanguageChoice(string code, string name, string countryCode) {
    /// <summary>
    /// The code of the language, which <see cref="Settings.SetupSettings.Language"/> holds when it is selected.
    /// </summary>
    public string Code { get; } = code;

    /// <summary>
    /// The name of the language, written in that language.
    /// </summary>
    public string Name { get; } = name;

    /// <summary>
    /// The two-letter code of the country whose flag stands for the language.
    /// </summary>
    public string CountryCode { get; } = countryCode;
}