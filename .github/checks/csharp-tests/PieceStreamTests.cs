using NUnit.Framework;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the stream that reads a file in pieces, as <see cref="StreamSource"/> reads it for CUE4Parse, on made-up
/// files whose bytes follow from their positions.
/// </summary>
public sealed class PieceStreamTests {
    /// <summary>The number of bytes of a file of five and a half pieces.</summary>
    private const long _smallLength = 5 * PieceStream.PieceLength + PieceStream.PieceLength / 2;

    /// <summary>The number of bytes of a file of over 39 GB, as the archive of the game has.</summary>
    private const long _largeLength = 39_254_065_482;

    /// <summary>The number of bytes of most reads.</summary>
    private const int _readLength = 100;

    /// <summary>
    /// A read gets the bytes at its position within a piece, at its start and its end, across the border of two pieces,
    /// as long as a piece and longer than one, and at positions beyond 2 GB and 4 GB, up to the last byte of the file.
    /// </summary>
    [TestCase(_smallLength, 1000, _readLength)]
    [TestCase(_smallLength, PieceStream.PieceLength, _readLength)]
    [TestCase(_smallLength, PieceStream.PieceLength - _readLength, _readLength)]
    [TestCase(_smallLength, PieceStream.PieceLength - 1, _readLength)]
    [TestCase(_smallLength, PieceStream.PieceLength + 1, PieceStream.PieceLength)]
    [TestCase(_smallLength, 1000, 3 * PieceStream.PieceLength)]
    [TestCase(_smallLength, _smallLength - _readLength, _readLength)]
    [TestCase(_largeLength, int.MaxValue - 50L, _readLength)]
    [TestCase(_largeLength, uint.MaxValue - 50L, _readLength)]
    [TestCase(_largeLength, 5_000_000_000, _readLength)]
    [TestCase(_largeLength, _largeLength - _readLength, _readLength)]
    public void AReadGetsTheBytesAtItsPosition(long length, long position, int count) =>
        Assert.That(Read(new MadeUpFile(length), position, count), Is.EqualTo(BytesAt(position, count)));

    /// <summary>
    /// A read that goes on past the end of the file gets the bytes up to the end, and one that begins there or behind
    /// it gets none.
    /// </summary>
    [TestCase(_smallLength, _smallLength - 30, 30)]
    [TestCase(_smallLength, _smallLength, 0)]
    [TestCase(_smallLength, _smallLength + 2 * PieceStream.PieceLength, 0)]
    [TestCase(2 * PieceStream.PieceLength, 2 * PieceStream.PieceLength - 30, 30)]
    [TestCase(2 * PieceStream.PieceLength, 2 * PieceStream.PieceLength, 0)]
    [TestCase(_largeLength, _largeLength - 30, 30)]
    [TestCase(0, 0, 0)]
    public void AReadEndsWithTheFile(long length, long position, int expected) =>
        Assert.That(Read(new MadeUpFile(length), position, _readLength), Is.EqualTo(BytesAt(position, expected)));

    /// <summary>
    /// A read of three pieces that begins at the end of the file but one piece gets that piece.
    /// </summary>
    [Test]
    public void ALongReadEndsWithTheFile() {
        const long position = _smallLength - PieceStream.PieceLength;
        Assert.That(Read(new MadeUpFile(_smallLength), position, 3 * PieceStream.PieceLength),
            Is.EqualTo(BytesAt(position, PieceStream.PieceLength)));
    }

    /// <summary>
    /// Many small reads in two pieces that lie side by side take two reads of the file, each of a whole piece.
    /// </summary>
    [Test]
    public void ReadsInKeptPiecesLeaveTheFileAlone() {
        MadeUpFile file = new(_smallLength);
        using PieceStream stream = new(file);

        foreach (int number in Enumerable.Range(0, 2 * PieceStream.PieceLength / _readLength)) {
            Read(stream, number * _readLength, _readLength);
        }

        (long, int)[] expected = [(0, PieceStream.PieceLength), (PieceStream.PieceLength, PieceStream.PieceLength)];
        Assert.That(file.Reads, Is.EqualTo(expected));
    }

    /// <summary>
    /// When one piece more than the kept ones is needed, the stream gives up the one whose last use is the longest ago.
    /// </summary>
    [Test]
    public void ANewPieceTakesThePlaceOfTheOneUsedLongestAgo() {
        MadeUpFile file = new(_largeLength);
        using PieceStream stream = new(file);

        foreach (int number in Enumerable.Range(0, PieceStream.KeptPieces).Append(0).Append(PieceStream.KeptPieces)) {
            ReadPiece(stream, number);
        }

        int before = file.Reads.Count;
        ReadPiece(stream, 0);
        Assert.That(file.Reads, Has.Count.EqualTo(before));
        ReadPiece(stream, 1);
        Assert.That(file.Reads, Has.Count.EqualTo(before + 1));
    }

    /// <summary>
    /// A read of more than a piece goes to the file as it is, and the stream keeps none of it.
    /// </summary>
    [Test]
    public void ALongReadIsNotKept() {
        const int count = PieceStream.PieceLength + 1;
        MadeUpFile file = new(_smallLength);
        using PieceStream stream = new(file);
        Read(stream, 10, count);
        Read(stream, 10, count);
        (long, int)[] expected = [(10, count), (10, count)];
        Assert.That(file.Reads, Is.EqualTo(expected));
    }

    /// <summary>
    /// A read that the file refuses throws what the file throws, and the next one asks the file again.
    /// </summary>
    [Test]
    public void ARefusedReadIsNotKept() {
        MadeUpFile file = new(_smallLength) { IsRefused = true };
        using PieceStream stream = new(file);
        Assert.That(() => Read(stream, 0, _readLength), Throws.TypeOf<IOException>());
        file.IsRefused = false;
        Assert.That(Read(stream, 0, _readLength), Is.EqualTo(BytesAt(0, _readLength)));
    }

    /// <summary>
    /// The bytes that a new stream over <paramref name="file"/> gives for a read of <paramref name="count"/> bytes at
    /// <paramref name="position"/>.
    /// </summary>
    private static byte[] Read(MadeUpFile file, long position, int count) {
        using PieceStream stream = new(file);
        return Read(stream, position, count);
    }

    /// <summary>
    /// The bytes that <paramref name="stream"/> gives for a read of <paramref name="count"/> bytes at
    /// <paramref name="position"/>.
    /// </summary>
    private static byte[] Read(PieceStream stream, long position, int count) {
        byte[] buffer = new byte[count];
        int read = new StreamSource(stream, CancellationToken.None).ReadAt(position, buffer, 0, count);
        return buffer[..read];
    }

    /// <summary>
    /// Reads the first bytes of the piece with <paramref name="number"/>.
    /// </summary>
    private static void ReadPiece(PieceStream stream, long number) =>
        Read(stream, number * PieceStream.PieceLength, _readLength);

    /// <summary>
    /// The <paramref name="count"/> bytes that a made-up file holds at <paramref name="position"/>.
    /// </summary>
    private static byte[] BytesAt(long position, int count) =>
        [.. Enumerable.Range(0, count).Select(index => ByteAt(position + index))];

    /// <summary>
    /// The byte that a made-up file holds at <paramref name="position"/>. Each byte of the position counts, so that
    /// bytes from a wrong place differ.
    /// </summary>
    private static byte ByteAt(long position) =>
        (byte)(position ^ (position >> 8) * 3 ^ (position >> 16) * 5 ^ (position >> 24) * 7 ^ (position >> 32) * 11);

    /// <summary>
    /// A file that takes no memory. It tells each read that it got.
    /// </summary>
    /// <param name="length">The number of its bytes.</param>
    private sealed class MadeUpFile(long length) : IFileSource {
        /// <summary>The position and the number of bytes of each read, in their order.</summary>
        private readonly List<(long Position, int Count)> _reads = [];

        /// <summary>Whether the file refuses each read.</summary>
        public bool IsRefused { get; set; }

        /// <summary>The position and the number of bytes of each read, in their order.</summary>
        public IReadOnlyList<(long Position, int Count)> Reads => _reads;

        /// <inheritdoc/>
        public long Length => length;

        /// <summary>
        /// Keeps the position and the number of bytes and returns the bytes. Throws <see cref="IOException"/> while
        /// the file refuses each read.
        /// </summary>
        public byte[] Read(long position, int count, CancellationToken stop) {
            _reads.Add((position, count));
            return IsRefused ? throw new IOException("The made-up file refuses the read.") : BytesAt(position, count);
        }
    }
}