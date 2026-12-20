namespace PalworldRandomizer.Core.FormatterTrial;

/// <summary>Holds the one-line initializer and query plants of the formatter trial.</summary>
internal static class WrappingPlants {
    /// <summary>Returns a builder with two members set.</summary>
    internal static UriBuilder TwoMembers() => new UriBuilder { Host = "example.com", Port = 8080 };

    /// <summary>Returns a builder with one member set.</summary>
    internal static UriBuilder OneMember() => new UriBuilder { Host = "example.com" };

    /// <summary>Returns an anonymous object with two members.</summary>
    internal static object AnonymousPair() => new { Name = "example", Size = 2 };

    /// <summary>Returns the doubles of the numbers above one.</summary>
    internal static IEnumerable<int> Doubles(int[] values) => from value in values where value > 1 select value * 2;
}