global using Verdict = (string Line, bool Ok);
using Microsoft.CodeAnalysis;

/// <summary>
/// A rule of the tool.
/// </summary>
/// <param name="Name">The name that runs the rule alone and that titles its error annotation.</param>
/// <param name="What">What the rule checks, as its printed lines name it.</param>
/// <param name="Problem">The problem that a checked item fails with, as its printed lines name it.</param>
/// <param name="Check">The check of the syntax trees of the files, or of the compiled projects.</param>
internal sealed record Rule(string Name, string What, string Problem,
    Func<IReadOnlyList<SyntaxTree>, Lazy<IProjects>, IEnumerable<Verdict>> Check) {
    /// <summary>
    /// A rule that checks one syntax tree at a time.
    /// </summary>
    public Rule(string name, string what, string problem, Func<SyntaxTree, IEnumerable<Verdict>> check)
        : this(name, what, problem, (trees, _) => trees.SelectMany(check)) {
    }
}