namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Review trial plants in patterns.
/// </summary>
internal static class PatternPlants {
    public static string Kind(object value) => value switch {
        System.Int32 => "a",
        Int64 => "b",
        _ => "c",
    };

    public static bool IsNumber(object value) => value is System.Int16 or Byte;

    public static bool IsWord(object value) => value is System.String;

    public static bool IsNotChar(object value) => value is not System.Char;

    public static bool IsDecimal(object value) => value is System.Decimal number && number > 0;

    public static string Case(object value) {
        switch (value) {
            case System.Double:
                return "d";
            case Single:
                return "s";
            default:
                return "o";
        }
    }
}