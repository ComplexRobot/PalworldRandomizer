using System.Text.RegularExpressions;

/// <summary>
/// The rules of the tool, with the words that each prints.
/// </summary>
internal static class RuleList {
    /// <summary>
    /// The first argument that runs every rule, in place of the name of one.
    /// </summary>
    public const string EveryRule = "all";

    /// <summary>
    /// The file of the patterns that the rule abbreviations looks for, from the top of the repo.
    /// </summary>
    private const string _abbreviationsFile = ".github/checks/Abbreviations.txt";

    /// <summary>
    /// Every rule for <see cref="EveryRule"/>, and otherwise the rule of that name, or none.
    /// </summary>
    public static List<Rule> Named(string name) =>
        [.. Rules().Where(rule => name == EveryRule || rule.Name == name)];

    /// <summary>
    /// The rules in the order in which they run.
    /// </summary>
    private static List<Rule> Rules() {
        Lazy<Regex> abbreviation = new(() => Abbreviations.Pattern(File.ReadLines(_abbreviationsFile)));
        return [
            new("blank-lines", "statements that open a scoped block",
                "without an empty line before them or with one below their comment", BlankLines.Check),
            new("doc-comments", "types and members", "without a /// documentation comment", DocComments.Check),
            new("method-length", "methods, constructors, accessors and local functions",
                "to split into methods of about 50 lines", MethodLength.Check),
            new("nesting", "statements", "deeper than three levels", Nesting.Check),
            new("static-state", "static and constant fields and static properties",
                "that can be assigned or that hold an object that can change", StaticState.Check),
            new("unsafe-code", "keywords", "that allow unsafe code", UnsafeCode.Check),
            new("suppressions", "attributes, #pragma warning and #nullable directives and first comments",
                "that suppress a diagnostic", Suppressions.Check),
            new("one-type-per-file", "files",
                "with more than one top-level type, or with another name than their type or one outside PascalCase",
                OneTypePerFile.Check),
            new("single-letter-names", "declared names", "of a single letter outside the exemptions",
                SingleLetterNames.Check),
            new("abbreviations", "declared names", "with an abbreviation that breaks the names rule",
                tree => Abbreviations.Check(tree, abbreviation.Value)),
            new("coalesce-shift-attribute-placement", "wrapped ?? and >>> operators and operators in attributes",
                "at the end of a line or on a line of their own, above their right operand",
                CoalesceShiftAttributePlacement.Check),
            new("catch-types", "catch clauses", "without a type, of type System.Exception or with an empty block",
                (_, projects) => CatchTypes.Check(projects.Value)),
            new("type-cycles", "types", "in a cycle of references",
                (_, projects) => TypeCycles.Check(projects.Value)),
        ];
    }
}