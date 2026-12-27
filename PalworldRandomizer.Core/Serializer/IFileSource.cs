namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Gives the bytes of a file from any position. A read blocks its thread until it is done, so it belongs on a
/// background thread.
/// </summary>
public interface IFileSource {
    /// <summary>The number of bytes of the file.</summary>
    long Length { get; }

    /// <summary>
    /// Returns the <paramref name="count"/> bytes that start at <paramref name="position"/>, all of which lie within
    /// <see cref="Length"/>. Throws <see cref="System.IO.IOException"/> when the system does not give them, and
    /// <see cref="OperationCanceledException"/> soon after <paramref name="stop"/> is signaled.
    /// </summary>
    byte[] Read(long position, int count, CancellationToken stop);
}