/// <summary>
/// The failure to read a compile: each problem of its description or its log, as a failure line.
/// </summary>
/// <param name="problems">Each problem, as a failure line.</param>
internal sealed class UnreadableCompileException(IReadOnlyList<string> problems)
    : Exception(string.Join(Environment.NewLine, problems)) {
    /// <summary>
    /// Each problem, as a failure line.
    /// </summary>
    public IReadOnlyList<string> Problems { get; } = problems;
}