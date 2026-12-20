namespace PalworldRandomizer.Core.FormatterTrial;

/// <summary>Holds the IDE0038 plants of the formatter trial.</summary>
internal static class PatternPlants {
    /// <summary>Tells whether the value is an integer above five.</summary>
    internal static bool IsLargeInteger(object o) {
        if (o is int && ((int)o) > 5) {
            return true;
        }

        return false;
    }

    /// <summary>Returns the value as an integer, or zero.</summary>
    internal static int AsInteger(object o) => o is int ? (int)o : 0;
}