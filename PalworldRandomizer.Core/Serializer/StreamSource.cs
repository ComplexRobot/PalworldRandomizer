using System.IO;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Holds one stream that any number of <see cref="StreamArchive"/> read at once, each at its own position, and
/// disposes it when the source is disposed. Disposing an archive of the source leaves the stream open for the others.
/// The stream must take a seek and then an asynchronous read, as the stream of a file picked in the browser does. One
/// seek and its read run at a time across all archives of the source, and a read blocks its thread until it is done,
/// so it belongs on a background thread.
/// </summary>
/// <param name="stream">The stream to read.</param>
/// <param name="stop">
/// Ends the read that runs and refuses each later one with an <see cref="OperationCanceledException"/>. A read of the
/// system that does not end is left alone.
/// </param>
public sealed class StreamSource(Stream stream, CancellationToken stop = default) : IDisposable {
    /// <summary>Held from the seek of a read until the read has its bytes.</summary>
    private readonly Lock _readLock = new();

    /// <summary>The number of bytes that the stream had when the source was made.</summary>
    public long Length { get; } = stream.Length;

    /// <summary>
    /// The first failure of the system to give bytes of the stream, or null. CUE4Parse drops the exception of a read,
    /// so the readers of an archive find the failure here.
    /// </summary>
    public IOException? ReadFailure { get; private set; }

    /// <summary>
    /// Reads <paramref name="count"/> bytes that start at <paramref name="position"/> into <paramref name="buffer"/>
    /// at <paramref name="offset"/> and returns how many it read. It reads fewer only at the end of the stream. Throws
    /// <see cref="IOException"/> and keeps it as <see cref="ReadFailure"/> when the system does not give the bytes,
    /// also when the stream ends before <see cref="Length"/>.
    /// </summary>
    public int ReadAt(long position, byte[] buffer, int offset, int count) {
        lock (_readLock) {
            try {
                return ReadBytes(position, buffer, offset, count);
            } catch (IOException failure) {
                ReadFailure ??= failure;
                throw;
            } catch (UnauthorizedAccessException failure) {
                IOException refusal = new(failure.Message, failure);
                ReadFailure ??= refusal;
                throw refusal;
            }
        }
    }

    /// <summary>
    /// Disposes the stream.
    /// </summary>
    public void Dispose() => stream.Dispose();

    /// <summary>
    /// Reads as <see cref="ReadAt"/> does, without keeping a failure.
    /// </summary>
    private int ReadBytes(long position, byte[] buffer, int offset, int count) {
        stop.ThrowIfCancellationRequested();
        stream.Seek(position, SeekOrigin.Begin);
        int total = 0;
        int read;

        do {
            read = stream.ReadAsync(buffer, offset + total, count - total, stop).WaitAsync(stop)
                .GetAwaiter().GetResult();
            total += read;
        } while (read != 0 && total < count);

        if (total < count && position + total < Length) {
            throw new EndOfStreamException($"The file ended after {position + total} of its {Length} bytes.");
        }

        return total;
    }
}