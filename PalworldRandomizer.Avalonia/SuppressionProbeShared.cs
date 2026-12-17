namespace PalworldRandomizer.Avalonia;

/// <summary>
/// Trial fixture for #161 in the code that both the desktop and the browser projects compile.
/// </summary>
internal static class SuppressionProbeShared {
    /// <summary>
    /// Returns a number through locals that the pragmas cover.
    /// </summary>
    /// <returns>The number.</returns>
    public static int Value() {
#pragma warning disable IDE1006 // Needed control in both projects.
        int Shared = 1;
#pragma warning restore IDE1006
#pragma warning disable IDE1006 // Bad case in both projects.
        int shared = Shared;
#pragma warning restore IDE1006
        return shared;
    }
}