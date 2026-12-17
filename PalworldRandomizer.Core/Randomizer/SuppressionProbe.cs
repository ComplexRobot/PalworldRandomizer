using System.Diagnostics.CodeAnalysis;
using Quiet = System.Diagnostics.CodeAnalysis.SuppressMessageAttribute;

namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// Trial fixture for #161: source suppressions that suppress a reported diagnostic, and others that suppress nothing.
/// </summary>
internal sealed class SuppressionProbe {
    /// <summary>
    /// Lookalike: text that reads like a pragma and a SuppressMessage attribute but is a string.
    /// </summary>
    private const string _lookalike = "#pragma warning disable IDE1006 [SuppressMessage(\"Style\", \"IDE1006\")]";

    /// <summary>
    /// Needed control: an attribute on a field that breaks the field naming rule.
    /// </summary>
    [SuppressMessage("Style", "IDE1006:Naming Styles", Justification = "Needed control.")]
    private readonly int first = 1;

    /// <summary>
    /// Bad case: an attribute on a field that the naming rule accepts.
    /// </summary>
    [SuppressMessage("Style", "IDE1006:Naming Styles", Justification = "Bad case.")]
    private readonly int _second = 2;

    /// <summary>
    /// Needed control: an attribute under an alias on a field that breaks the naming rule.
    /// </summary>
    [Quiet("Style", "IDE1006")]
    private readonly int third = 3;

    /// <summary>
    /// Needed control and bad case: two attributes for one ID on one field, of which the first suppresses.
    /// </summary>
    [UnconditionalSuppressMessage("Style", "IDE1006")]
    [SuppressMessage("Style", "IDE1006")]
    private readonly int fourth = 4;

    /// <summary>
    /// Bad case: an attribute for a compiler warning, which no attribute suppresses.
    /// </summary>
    [SuppressMessage("Compiler", "CS0168")]
    private readonly int _fifth = 5;

    /// <summary>
    /// Unsupported form: an attribute that names its check ID argument.
    /// </summary>
    [SuppressMessage("Style", checkId: "IDE1006")]
    private readonly int sixth = 6;

    /// <summary>
    /// Returns the sum of the fields and of the locals that the pragmas cover.
    /// </summary>
    /// <returns>The sum.</returns>
    public int Total() {
        // Lookalike: #pragma warning disable CS0168 in a comment.
#pragma warning disable IDE1006 // Needed control.
        int Sum = first + _second + third + fourth + _fifth + sixth;
#pragma warning restore IDE1006
#pragma warning disable CS0219, IDE1006 // Bad case: both IDs suppress nothing.
        int total = Sum + _lookalike.Length;
#pragma warning restore CS0219, IDE1006
#pragma warning disable 168, IDE1006 // Needed control: both IDs, the first by its number.
        int Unused;
#pragma warning restore 168, IDE1006
#pragma warning disable CS0168, IDE1006 // CS0168 is a needed control and IDE1006 a bad case.
        int unusedToo;
#pragma warning restore CS0168, IDE1006
#pragma warning disable IDE1006 // Bad case: the later disable of the same ID covers the local below.
#pragma warning disable IDE1006 // Needed control.
        int Twice = total;
#pragma warning restore IDE1006
#if DEBUG
#pragma warning disable IDE1006 // Needed control in the Debug build that the check runs.
        int Debugged = Twice;
#pragma warning restore IDE1006
        return Debugged;
#else
#pragma warning disable IDE1006 // Bad case: code that no build of the check compiles.
        return Twice;
#endif
    }

    /// <summary>
    /// Returns the first field through a local that the method's attribute covers.
    /// </summary>
    /// <returns>The first field.</returns>
    [SuppressMessage("Style", "IDE1006", Justification = "Needed control: the local after the restore.")]
    public int Outside() {
#pragma warning disable IDE1006 // Bad case: the only IDE1006 of the method lies after the restore.
        int inside = first;
#pragma warning restore IDE1006
        int Outer = inside;
        return Outer;
    }
}