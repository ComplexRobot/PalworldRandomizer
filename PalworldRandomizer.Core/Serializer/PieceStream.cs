using System.IO;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Reads a file in pieces of <see cref="PieceLength"/> bytes and keeps the <see cref="KeptPieces"/> pieces that were
/// used last. Loading the game data reads the same places again and again in thousands of small reads, and in the
/// browser each read of the file costs milliseconds, whatever its size. Every read blocks its thread, and one thread
/// uses the stream at a time.
/// </summary>
/// <param name="file">The file to read.</param>
public sealed class PieceStream(IFileSource file) : Stream {
    /// <summary>The number of bytes of a piece. Only the last piece of a file has fewer.</summary>
    public const int PieceLength = 64 * 1024;

    /// <summary>The most pieces that stay in memory, which take 4 MiB.</summary>
    public const int KeptPieces = 64;

    /// <summary>The kept pieces by their number in the file, the one that was used last at the end.</summary>
    private readonly OrderedDictionary<long, byte[]> _pieces = [];

    /// <inheritdoc/>
    public override bool CanRead => true;

    /// <inheritdoc/>
    public override bool CanSeek => true;

    /// <inheritdoc/>
    public override bool CanWrite => false;

    /// <inheritdoc/>
    public override long Length => file.Length;

    /// <inheritdoc/>
    public override long Position { get; set; }

    /// <summary>
    /// Reads up to <paramref name="count"/> bytes at <see cref="Position"/> and moves the position past them. A read
    /// ends with the piece in which it begins. One of more than a piece goes to the file as it is, because it would
    /// push the kept pieces out of memory.
    /// </summary>
    public override int Read(byte[] buffer, int offset, int count) =>
        Read(buffer.AsSpan(offset, count), CancellationToken.None);

    /// <summary>
    /// Reads as <see cref="Read(byte[], int, int)"/> does, on the calling thread, and returns an ended task. A wait for
    /// a thread of the thread pool would never end while each of them waits for a read.
    /// </summary>
    public override Task<int> ReadAsync(byte[] buffer, int offset, int count, CancellationToken cancellationToken) =>
        Task.FromResult(Read(buffer.AsSpan(offset, count), cancellationToken));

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
    /// Does nothing: the stream is never written.
    /// </summary>
    public override void Flush() { }

    /// <summary>
    /// Throws <see cref="NotSupportedException"/>: the stream is read-only.
    /// </summary>
    public override void SetLength(long value) => throw new NotSupportedException();

    /// <summary>
    /// Throws <see cref="NotSupportedException"/>: the stream is read-only.
    /// </summary>
    public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();

    /// <summary>
    /// Copies bytes at <see cref="Position"/> into <paramref name="target"/>, moves the position past them and returns
    /// how many it copied, which is 0 only at the end of the file and for an empty target.
    /// </summary>
    private int Read(Span<byte> target, CancellationToken stop) {
        int count = (int)Math.Clamp(Length - Position, 0, target.Length);

        if (count == 0) {
            return 0;
        }

        ReadOnlySpan<byte> bytes = count > PieceLength
            ? file.Read(Position, count, stop)
            : RestOfPiece(stop);
        int copied = Math.Min(bytes.Length, count);
        bytes[..copied].CopyTo(target);
        Position += copied;
        return copied;
    }

    /// <summary>
    /// The bytes from <see cref="Position"/> to the end of the piece in which it lies.
    /// </summary>
    private ReadOnlySpan<byte> RestOfPiece(CancellationToken stop) {
        (long number, long start) = Math.DivRem(Position, PieceLength);
        return UsePiece(number, stop).AsSpan((int)start);
    }

    /// <summary>
    /// Returns the piece with <paramref name="number"/>, from the file when it is not kept, and keeps it as the one
    /// used last in the place of the one whose last use is the longest ago.
    /// </summary>
    private byte[] UsePiece(long number, CancellationToken stop) {
        if (!_pieces.Remove(number, out byte[]? piece)) {
            long start = number * PieceLength;
            piece = file.Read(start, (int)Math.Min(PieceLength, Length - start), stop);
        }

        _pieces.Add(number, piece);

        if (_pieces.Count > KeptPieces) {
            _pieces.RemoveAt(0);
        }

        return piece;
    }
}