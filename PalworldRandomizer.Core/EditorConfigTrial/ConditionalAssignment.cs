namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Chooses an answer by an if statement and by a conditional expression.
/// </summary>
public sealed class ConditionalAssignment {
    /// <summary>
    /// The answer for the flag, assigned in an if statement.
    /// </summary>
    public string Branched(bool flag) {
        string answer;

        if (flag) {
            answer = "yes";
        } else {
            answer = "no";
        }

        return answer;
    }

    /// <summary>
    /// The answer for the flag, chosen by a conditional expression.
    /// </summary>
    public string Conditional(bool flag) => flag ? "yes" : "no";
}