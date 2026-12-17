namespace PalworldRandomizer.Core.StyleTrial;

/// <summary>
/// Doubles a sum, with one parameter and one local named in uppercase beside a camelCase parameter and local.
/// </summary>
public sealed class LocalNameTrial {
    /// <summary>
    /// Returns twice the sum of <paramref name="First"/> and <paramref name="second"/>.
    /// </summary>
    public int DoubledSum(int First, int second) {
        int Total = First + second;
        int doubled = Total * 2;
        return doubled;
    }
}