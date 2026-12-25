using Microsoft.CodeAnalysis;

/// <summary>
/// The errors among the diagnostics of the compiler and of the source generators.
/// </summary>
internal static class CompileErrors {
    /// <summary>
    /// The text of each diagnostic that is an error.
    /// </summary>
    public static IEnumerable<string> Among(IEnumerable<Diagnostic> diagnostics) => diagnostics
        .Where(item => item.Severity == DiagnosticSeverity.Error)
        .Select(item => item.ToString());
}