using System.Globalization;
using System.Text.RegularExpressions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Writes the date in the name of a generated file. <c>.github/checks/FileNameDates.json</c> holds formats with their
/// results.
/// </summary>
public static partial class FileNameDate {
    /// <summary>
    /// Writes <paramref name="time"/> in <paramref name="format"/>, the same in every language and calendar of the
    /// system. The format is read from the left. The longest group of letters that fits gives its part of the date, as
    /// in the custom date formats of .NET, and every other character is copied.
    /// </summary>
    public static string Write(DateTime time, string format) => GroupRegex().Replace(format, group =>
        // .NET reads a single letter as a custom format only behind a percent sign.
        time.ToString(group.Length == 1 ? $"%{group.Value}" : group.Value, CultureInfo.InvariantCulture));

    /// <summary>Matches each group of letters that stands for a part of the date, the longest one first.</summary>
    [GeneratedRegex("yyyy|yy|MM?|dd?|HH?|hh?|mm?|ss?|tt")]
    private static partial Regex GroupRegex();
}