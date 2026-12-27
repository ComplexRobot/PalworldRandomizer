using System.IO;
using OffiUtils;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Lets CUE4Parse read a <see cref="StreamSource"/> by offset from any thread, at a position of its own. A read blocks
/// its thread until it is done, so it belongs on a background thread.
/// </summary>
/// <param name="source">The source to read. Disposing the archive leaves it open.</param>
public sealed class StreamArchive(StreamSource source) : RandomAccessStream {
    /// <summary>True when the archive made its source itself, and disposing the archive disposes the source.</summary>
    private readonly bool _ownsSource;

    /// <summary>
    /// An archive that reads <paramref name="stream"/> through a <see cref="StreamSource"/> of its own. Disposing the
    /// archive disposes <paramref name="stream"/>.
    /// </summary>
    /// <param name="stream">
    /// The stream to read. It must take a seek and then an asynchronous read, as <see cref="StreamSource"/> says.
    /// </param>
    /// <param name="stop">Ends the reads of the source.</param>
    public StreamArchive(Stream stream, CancellationToken stop = default) : this(new StreamSource(stream, stop)) =>
        _ownsSource = true;

    /// <summary>The first failure of the system to give bytes of the source, or null.</summary>
    public IOException? ReadFailure => source.ReadFailure;

    /// <inheritdoc/>
    public override bool CanRead => true;

    /// <inheritdoc/>
    public override bool CanSeek => true;

    /// <inheritdoc/>
    public override bool CanWrite => false;

    /// <inheritdoc/>
    public override long Length => source.Length;

    /// <inheritdoc/>
    public override long Position { get; set; }

    /// <summary>
    /// Reads <paramref name="count"/> bytes that start at <paramref name="position"/> into <paramref name="buffer"/>
    /// at <paramref name="offset"/> through the source and returns how many it read. It reads fewer only at the end of
    /// the stream.
    /// </summary>
    public override int ReadAt(long position, byte[] buffer, int offset, int count) =>
        source.ReadAt(position, buffer, offset, count);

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
    /// Disposes the source when <paramref name="disposing"/> is true and the archive made the source itself.
    /// </summary>
    protected override void Dispose(bool disposing) {
        if (disposing && _ownsSource) {
            source.Dispose();
        }

        base.Dispose(disposing);
    }
}