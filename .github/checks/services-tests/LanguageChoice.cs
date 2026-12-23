namespace ServicesTests;

/// <summary>
/// One language of the language list in <c>Metadata/Languages.yml</c>.
/// </summary>
internal sealed class LanguageChoice(string code, string name, string countryCode) {
    /// <summary>
    /// The code of the language.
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