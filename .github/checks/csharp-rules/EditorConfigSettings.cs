using Microsoft.CodeAnalysis;

/// <summary>
/// The settings that the .editorconfig files give a C# file, read with the compiler's own reader, and the verdicts on
/// the settings that a rule enforces. A file gets the settings of each .editorconfig file in its folder and in the
/// folders above it, up to the one marked root, and a closer file overrides a farther one.
/// </summary>
internal static class EditorConfigSettings {
    /// <summary>
    /// The name of an EditorConfig file.
    /// </summary>
    private const string _fileName = ".editorconfig";

    /// <summary>
    /// The character that separates the value of a setting from the severity written after it.
    /// </summary>
    private const char _severitySeparator = ':';

    /// <summary>
    /// The value that the .editorconfig files give the file for the key, without a severity written after a colon, or
    /// null when none of them sets the key.
    /// </summary>
    private static string? Value(string file, string key) =>
        Options(Path.GetFullPath(file)).TryGetValue(key, out string? setting)
            ? setting.Split(_severitySeparator)[0].Trim()
            : null;

    /// <summary>
    /// The verdict on the value that the .editorconfig files give the file for the key: it passes when the value is one
    /// of the values the rule supports, and fails naming the key when no file sets it or it holds another value.
    /// </summary>
    public static Verdict Judge(string file, string key, IReadOnlyCollection<string> supported) =>
        Judge(file, key, Value(file, key), supported);

    /// <summary>
    /// The verdicts on the settings, followed by the verdicts of the rule that the settings direct when every setting
    /// passes.
    /// </summary>
    public static IEnumerable<Verdict> WhenSupported(IReadOnlyCollection<Verdict> settings,
        Func<IEnumerable<Verdict>> judged) => settings.All(static setting => setting.Ok)
        ? [.. settings, .. judged()]
        : settings;

    /// <summary>
    /// The verdict on the value of the key, or on its absence when the value is null.
    /// </summary>
    private static Verdict Judge(string file, string key, string? value, IReadOnlyCollection<string> supported) => (
        value == null
            ? $"{file}: no {_fileName} file sets {key}"
            : $"{file}: {key} = {value}, a value the rule does not support; it supports "
                + string.Join(" or ", supported),
        value != null && supported.Contains(value));

    /// <summary>
    /// The options of every section of the .editorconfig files that applies to the file at the full path, by key in
    /// lower case, each value as written, with its severity.
    /// </summary>
    private static IReadOnlyDictionary<string, string> Options(string path) =>
        AnalyzerConfigSet.Create(Configs(path)).GetOptionsForSourcePath(path).AnalyzerOptions;

    /// <summary>
    /// The .editorconfig files in the folder of the file at the full path and in the folders above it, parsed.
    /// </summary>
    private static List<AnalyzerConfig> Configs(string path) => [
        .. Folders(path)
            .Select(static folder => Path.Combine(folder, _fileName))
            .Where(File.Exists)
            .Select(static config => AnalyzerConfig.Parse(File.ReadAllText(config), config)),
    ];

    /// <summary>
    /// The folders that hold the file at the full path, from its own folder up to the root of the file system.
    /// </summary>
    private static IEnumerable<string> Folders(string path) {
        for (string? folder = Path.GetDirectoryName(path); folder != null; folder = Path.GetDirectoryName(folder)) {
            yield return folder;
        }
    }
}