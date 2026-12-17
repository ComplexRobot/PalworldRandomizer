using System.IO;
using SharpYaml.Model;

namespace PalworldRandomizer.Core.Localization;

/// <summary>
/// Reads the languages from <c>Metadata/Languages.yml</c>, which the build embeds in the assembly. The file is a list
/// with one entry per language, holding its code, the country of its flag and its name.
/// </summary>
public sealed class LanguageList : ILanguageList {
    /// <summary>
    /// The name of the embedded resource that holds <c>Metadata/Languages.yml</c>.
    /// </summary>
    private const string _resourceName = "PalworldRandomizer.Core.Metadata.Languages.yml";

    /// <inheritdoc/>
    public IReadOnlyList<LanguageChoice> Read() {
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