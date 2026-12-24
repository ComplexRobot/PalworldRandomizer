using System.Text.Json;
using Microsoft.CodeAnalysis.CSharp;

/// <summary>
/// One project as csharp_projects.sh described it: the properties and items that MSBuild gave for it as JSON.
/// </summary>
/// <param name="json">The JSON object of the project.</param>
internal sealed class ProjectDescription(JsonElement json) {
    /// <summary>
    /// The path of the project's output assembly.
    /// </summary>
    public string TargetPath => Property("TargetPath");

    /// <summary>
    /// The project's assembly name.
    /// </summary>
    public string Name => Path.GetFileNameWithoutExtension(TargetPath);

    /// <summary>
    /// Whether the project's output is a library and no program.
    /// </summary>
    public bool IsLibrary => Property("OutputType") == "Library";

    /// <summary>
    /// Whether the project allows unsafe code.
    /// </summary>
    public bool AllowsUnsafeCode => Property("AllowUnsafeBlocks") == "true";

    /// <summary>
    /// The DefineConstants and the language version of the project, as parse options.
    /// </summary>
    public CSharpParseOptions ParseOptions => CSharpParseOptions.Default
        .WithLanguageVersion(LanguageVersionFacts.TryParse(Property("LangVersion"), out LanguageVersion version)
            ? version
            : LanguageVersion.Default)
        .WithPreprocessorSymbols(Property("DefineConstants").Split(';', StringSplitOptions.RemoveEmptyEntries));

    /// <summary>
    /// The full paths of the C# files that the project compiles.
    /// </summary>
    public IEnumerable<string> Sources => Items("Compile");

    /// <summary>
    /// The full paths of the assemblies that the project references, with reference assemblies where they exist.
    /// </summary>
    public IEnumerable<string> References => Items("ReferencePathWithRefAssemblies");

    /// <summary>
    /// The full paths of the assemblies that hold the project's analyzers and source generators.
    /// </summary>
    public IEnumerable<string> Analyzers => Items("Analyzer");

    /// <summary>
    /// The full paths of the files that the project hands to its source generators, each once.
    /// </summary>
    public IEnumerable<string> AdditionalFiles => Items("AdditionalFiles").Distinct();

    /// <summary>
    /// The path of the editor config that MSBuild generated for the source generators.
    /// </summary>
    public string GeneratedConfig => Property("GeneratedMSBuildEditorConfigFile");

    /// <summary>
    /// The text of one of the project's properties.
    /// </summary>
    private string Property(string name) => json.GetProperty("Properties").GetProperty(name).GetString() ?? "";

    /// <summary>
    /// The full paths of the project's items of one type, none when the JSON lists none.
    /// </summary>
    private IEnumerable<string> Items(string type) =>
        json.GetProperty("Items").TryGetProperty(type, out JsonElement items)
            ? items.EnumerateArray().Select(item => item.GetProperty("FullPath").GetString()!)
            : [];
}