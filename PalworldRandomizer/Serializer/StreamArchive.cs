using System.IO;
using OffiUtils;

namespace PalworldRandomizer.Serializer;

/// <summary>
/// Lets CUE4Parse read <paramref name="stream"/> by offset from any thread. The stream must take a seek and then an
/// asynchronous read, as the stream of a file picked in the browser does. One seek and its read run at a time, and a
/// read blocks its thread until it is done, so it belongs on a background thread. Disposing the archive disposes
/// <paramref name="stream"/>.
/// </summary>
/// <param name="stream">The stream to read.</param>
public sealed class StreamArchive(Stream stream) : RandomAccessStream {
    /// <summary>Held from the seek of a read until the read has its bytes.</summary>
    private readonly Lock readLock = new();

    /// <inheritdoc/>
    public override bool CanRead => true;

    /// <inheritdoc/>
    public override bool CanSeek => true;

    /// <inheritdoc/>
    public override bool CanWrite => false;

    /// <inheritdoc/>
    public override long Length => stream.Length;

    /// <inheritdoc/>
    public override long Position { get; set; }

    /// <summary>
    /// Reads <paramref name="count"/> bytes that start at <paramref name="position"/> into <paramref name="buffer"/>
    /// at <paramref name="offset"/> and returns how many it read. It reads fewer only at the end of the stream.
    /// </summary>
    public override int ReadAt(long position, byte[] buffer, int offset, int count) {
        lock (readLock) {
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
    /// Runs <see cref="ReadAt(long, byte[], int, int)"/> on a thread of the thread pool.
    /// </summary>
    public override Task<int> ReadAtAsync(long position, byte[] buffer, int offset, int count,
        CancellationToken cancellationToken = default) =>
        Task.Run(() => ReadAt(position, buffer, offset, count), cancellationToken);

    /// <summary>
    /// Reads up to <paramref name="count"/> bytes at <see cref="Position"/> and moves the position past them.
    /// </summary>
    public override int Read(byte[] buffer, int offset, int count) {
        int read = ReadAt(Position, buffer, offset, count);
        Position += read;
        return read;
    }

    /// <summary>
    /// Sets <see cref="Position"/> to <paramref name="offset"/> counted from <paramref name="origin"/> and returns it.
    /// </summary>
    public override long Seek(long offset, SeekOrigin origin) => Position = origin switch {
        SeekOrigin.Begin => offset,
        SeekOrigin.Current => Position + offset,
        SeekOrigin.End => Length + offset,
        _ => throw new ArgumentOutOfRangeException(nameof(origin)),
    };

    /// <summary>
    /// Does nothing: the archive is never written.
    /// </summary>
    public override void Flush() { }

    /// <summary>
    /// Throws <see cref="NotSupportedException"/>: the archive is read-only.
    /// </summary>
    public override void SetLength(long value) => throw new NotSupportedException();

    /// <summary>
    /// Throws <see cref="NotSupportedException"/>: the archive is read-only.
    /// </summary>
    public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();

    /// <summary>
    /// Disposes the wrapped stream when <paramref name="disposing"/> is true.
    /// </summary>
    protected override void Dispose(bool disposing) {
        if (disposing) {
            stream.Dispose();
        }

        base.Dispose(disposing);
    }
}