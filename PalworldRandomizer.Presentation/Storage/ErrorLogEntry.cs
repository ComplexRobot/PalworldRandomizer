using System.Globalization;
using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// Forms the finished entries that the app appends to its error log.
/// </summary>
internal static class ErrorLogEntry {
    /// <summary>
    /// The format of the time of an entry: UTC, ending in Z.
    /// </summary>
    private const string _utcTimeFormat = "u";

    /// <summary>
    /// The entry of <paramref name="exception"/> at <paramref name="time"/>: the time in UTC, which ends in Z, then the
    /// exception, in the core's form of an entry.
    /// </summary>
    /// <param name="exception">The exception to log.</param>
    /// <param name="time">The time the exception is logged at.</param>
    /// <returns>The finished entry.</returns>
    public static string Of(Exception exception, DateTimeOffset time) =>
        UAssetData.ErrorLogEntry(time.ToString(_utcTimeFormat, CultureInfo.InvariantCulture), exception);
}