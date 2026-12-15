using System.IO;
using System.Reflection;

namespace PalworldRandomizer.Core.Localization;

/// <summary>
/// Reads the language files of <c>Metadata/Locales</c> that the build embedded in the assembly.
/// </summary>
public static class LocaleFiles {
    /// <summary>
    /// The start of the resource name of each language file.
    /// </summary>
    private const string Prefix = "PalworldRandomizer.Core.Metadata.Locales.";

    /// <summary>
    /// The ending of the resource name of each language file.
    /// </summary>
    private const string Ending = ".yml";

    /// <summary>
    /// The YAML text of each language file by its language code.
    /// </summary>
    public static IReadOnlyDictionary<string, string> Read() {
        Assembly assembly = typeof(LocaleFiles).Assembly;
        return assembly.GetManifestResourceNames()
            .Where(name => name.StartsWith(Prefix, StringComparison.Ordinal))
            .ToDictionary(name => name[Prefix.Length..^Ending.Length], name => ReadText(assembly, name));
    }

    /// <summary>
    /// The text of the embedded file <paramref name="name"/>.
    /// </summary>
    private static string ReadText(Assembly assembly, string name) {
        using StreamReader reader = new(assembly.GetManifestResourceStream(name)!);
        return reader.ReadToEnd();
    }
}