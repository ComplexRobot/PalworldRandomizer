using System.IO;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Holds one stream that any number of <see cref="StreamArchive"/> read at once, each at its own position, and
/// disposes it when the source is disposed. Disposing an archive of the source leaves the stream open for the others.
/// The stream must take a seek and then an asynchronous read, as the stream of a file picked in the browser does. One
/// seek and its read run at a time across all archives of the source, and a read blocks its thread until it is done,
/// so it belongs on a background thread.
/// </summary>
/// <remarks>
/// In the browser, every stream that <c>IStorageFile.OpenReadAsync</c> returns for a file picked through the page's
/// file input reads through the same JavaScript object, and disposing any of them disposes that object for all of
/// them. A caller therefore opens one stream per picked file, hands it to one source and keeps the source for as long
/// as it keeps the file, and gives each <see cref="IGameFileLoader.Open"/> its own archive of that source.
/// </remarks>
/// <param name="stream">The stream to read.</param>
public sealed class StreamSource(Stream stream) : IDisposable {
    /// <summary>Held from the seek of a read until the read has its bytes.</summary>
    private readonly Lock _readLock = new();

    /// <summary>The number of bytes of the stream.</summary>
    public long Length => stream.Length;

    /// <summary>
    /// Reads <paramref name="count"/> bytes that start at <paramref name="position"/> into <paramref name="buffer"/>
    /// at <paramref name="offset"/> and returns how many it read. It reads fewer only at the end of the stream.
    /// </summary>
    public int ReadAt(long position, byte[] buffer, int offset, int count) {
        lock (_readLock) {
            stream.Seek(position, SeekOrigin.Begin);
            int total = 0;
            int read;

            do {
                read = stream.ReadAsync(buffer, offset + total, count - total).GetAwaiter().GetResult();
                total += read;
            } while (read != 0 && total < count);

            return total;
        }
    }

    /// <summary>
    /// Disposes the stream.
    /// </summary>
    public void Dispose() => stream.Dispose();
}