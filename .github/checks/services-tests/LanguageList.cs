using SharpYaml.Model;

namespace ServicesTests;

/// <summary>
/// Reads the languages from <c>Metadata/Languages.yml</c>, which the services tests embed. The file is a list with one
/// entry per language, holding its code, the country of its flag and its name.
/// </summary>
internal static class LanguageList {
    /// <summary>
    /// The name of the embedded resource that holds <c>Metadata/Languages.yml</c>.
    /// </summary>
    private const string _resourceName = "Languages.yml";

    /// <summary>
    /// Reads every language of <c>Metadata/Languages.yml</c>, in the order of the file.
    /// </summary>
    public static IReadOnlyList<LanguageChoice> Read() {
        using StreamReader reader = new(typeof(LanguageList).Assembly.GetManifestResourceStream(_resourceName)!);
        return ((YamlSequence)YamlStream.Load(reader)[0].Contents!)
            .Cast<YamlMapping>()
            .Select(entry => new LanguageChoice(Text(entry["code"]), Text(entry["name"]), Text(entry["country"])))
            .ToList()
            .AsReadOnly();
    }

    /// <summary>
    /// The text of the scalar <paramref name="element"/>.
    /// </summary>
    private static string Text(YamlElement? element) => ((YamlValue)element!).Value;
}