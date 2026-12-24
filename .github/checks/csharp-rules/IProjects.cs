global using TrackedTree = (Microsoft.CodeAnalysis.SyntaxTree Tree, Microsoft.CodeAnalysis.SemanticModel Model);

/// <summary>
/// The compiled projects of the repo, for the rules that judge what the names in the files resolve to.
/// </summary>
internal interface IProjects {
    /// <summary>
    /// What makes the compilations unfit to judge the files, one line each.
    /// </summary>
    IReadOnlyList<string> Problems { get; }

    /// <summary>
    /// Each tracked file with the semantic model of the compilation it is in.
    /// </summary>
    IEnumerable<TrackedTree> TrackedTrees();
}