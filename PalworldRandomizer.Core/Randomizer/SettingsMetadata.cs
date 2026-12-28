using System.Globalization;
using System.IO;
using SharpYaml.Model;

namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// Reads <c>Metadata/Settings.yaml</c>, which the build embeds in the assembly. The file is a list of groups, one
/// per category of the page with the settings. Each group lists the entries of its settings, and each entry holds the
/// setting's internal name, type and default value next to what the page needs to show and change it.
/// </summary>
public sealed class SettingsMetadata : ISettingsMetadata {
    /// <summary>The name of the embedded resource that holds <c>Metadata/Settings.yaml</c>.</summary>
    private const string _resourceName = "PalworldRandomizer.Core.Metadata.Settings.yaml";

    /// <summary>Reads the embedded file and returns the default value of every setting in it, in file order.</summary>
    public SettingValues Defaults() {
        using StreamReader reader = new(typeof(SettingsMetadata).Assembly.GetManifestResourceStream(_resourceName)!);
        return new(((YamlSequence)YamlStream.Load(reader)[0].Contents!)
            .Cast<YamlMapping>()
            .SelectMany(group => (YamlSequence)group["settings"]!)
            .Cast<YamlMapping>()
            .ToDictionary(entry => Text(entry["name"]), entry => Value(Text(entry["type"]), entry["default"]!)));
    }

    /// <summary>The text of the scalar <paramref name="element"/>.</summary>
    private static string Text(YamlElement? element) => ((YamlValue)element!).Value;

    /// <summary>
    /// Converts the default value <paramref name="element"/> of a setting to the C# type that the entry's
    /// <paramref name="type"/> field names.
    /// </summary>
    private static object Value(string type, YamlElement element) => type switch {
        "bool" => bool.Parse(Text(element)),
        "int" => int.Parse(Text(element), CultureInfo.InvariantCulture),
        "decimal" => decimal.Parse(Text(element), CultureInfo.InvariantCulture),
        "choice" => Text(element),
        "int list" => ((YamlSequence)element)
            .Select(item => int.Parse(Text(item), CultureInfo.InvariantCulture))
            .ToArray(),
        _ => throw new InvalidDataException($"Unknown setting type '{type}'."),
    };
}