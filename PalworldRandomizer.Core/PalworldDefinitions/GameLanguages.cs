using System.IO;
using SharpYaml.Model;

namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// The languages of the app, and where the archive of the game holds its tables in each of them. The game keeps its
/// tables in Japanese, and a copy of each table with texts in a folder for every other language that it has.
/// </summary>
public static class GameLanguages {
    /// <summary>The code of English, whose names the output log and the generated files use.</summary>
    public const string English = "en";

    /// <summary>The name of the embedded resource that holds <c>Metadata/Languages.yml</c>.</summary>
    private const string _resourceName = "PalworldRandomizer.Core.Metadata.Languages.yml";

    /// <summary>The code of Japanese, the language of the tables outside the folders of the languages.</summary>
    private const string _japanese = "ja";

    /// <summary>The code of European Spanish.</summary>
    private const string _europeanSpanish = "es-ES";

    /// <summary>The folder of European Spanish in the archive.</summary>
    private const string _europeanSpanishFolder = "es";

    /// <summary>The code of Latin American Spanish.</summary>
    private const string _latinAmericanSpanish = "es-419";

    /// <summary>The folder of Latin American Spanish in the archive.</summary>
    private const string _latinAmericanSpanishFolder = "es-MX";

    /// <summary>Reads the codes of the languages from <c>Metadata/Languages.yml</c>, in file order.</summary>
    public static IReadOnlyList<string> ReadCodes() {
        using StreamReader reader = new(typeof(GameLanguages).Assembly.GetManifestResourceStream(_resourceName)!);
        return [.. ((YamlSequence)YamlStream.Load(reader)[0].Contents!)
            .Cast<YamlMapping>()
            .Select(entry => ((YamlValue)entry["code"]!).Value)];
    }

    /// <summary>
    /// The path of the copy in the language with the code <paramref name="language"/> of the table that is at
    /// <paramref name="path"/> in Japanese. The game can lack that copy.
    /// </summary>
    public static string PathIn(string language, string path) => language switch {
        _japanese => path,
        _europeanSpanish => PathInFolder(_europeanSpanishFolder, path),
        _latinAmericanSpanish => PathInFolder(_latinAmericanSpanishFolder, path),
        _ => PathInFolder(language, path),
    };

    /// <summary>
    /// The path of the copy of the table at <paramref name="path"/> in the <paramref name="folder"/> of a language.
    /// </summary>
    private static string PathInFolder(string folder, string path) =>
        $"{GameArchive.ContentRoot}/{GameArchive.LanguagesFolder}/{folder}{path[GameArchive.ContentRoot.Length..]}";
}