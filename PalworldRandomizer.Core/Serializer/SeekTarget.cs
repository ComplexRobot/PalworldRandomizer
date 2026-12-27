using System.IO;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Works out where a seek in a stream leads.
/// </summary>
internal static class SeekTarget {
    /// <summary>
    /// The position in <paramref name="stream"/> that lies <paramref name="offset"/> bytes after
    /// <paramref name="origin"/>. Leaves the stream where it is.
    /// </summary>
    public static long Find(Stream stream, long offset, SeekOrigin origin) => origin switch {
        SeekOrigin.Begin => offset,
        SeekOrigin.Current => stream.Position + offset,
        SeekOrigin.End => stream.Length + offset,
        _ => throw new ArgumentOutOfRangeException(nameof(origin)),
    };
}