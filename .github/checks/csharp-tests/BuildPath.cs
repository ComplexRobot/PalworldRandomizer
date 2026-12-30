using System.Reflection;

namespace CSharpTests;

/// <summary>
/// The paths that the build writes into this assembly, for what the tests read from the repo.
/// </summary>
internal static class BuildPath {
    /// <summary>
    /// The path with that name in the project file.
    /// </summary>
    public static string Of(string name) => typeof(BuildPath).Assembly
        .GetCustomAttributes<AssemblyMetadataAttribute>().Single(item => item.Key == name).Value!;
}