using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the game file loader, its stream archive and source and its check of the character tables, on synthetic
/// inputs.
/// </summary>
public sealed class GameFileLoaderTests {
    /// <summary>The number of bytes of a random archive.</summary>
    private const int _archiveLength = 1024 * 1024;

    /// <summary>The number of bytes of a random mapping file.</summary>
    private const int _mappingsLength = 5000;

    /// <summary>The seed of the random bytes, so that every run gets the same bytes.</summary>
    private const int _seed = 14;

    /// <summary>The game version passed to <see cref="GameFileLoader.Open"/>.</summary>
    private const string _savedGameVersion = "0.0.0.0";

    /// <summary>The number of threads that read the stream archive at once.</summary>
    private const int _readerCount = 4;

    /// <summary>The number of reads each thread makes.</summary>
    private const int _readsPerReader = 2000;

    /// <summary>The number of bytes of each read.</summary>
    private const int _readLength = 4096;

    /// <summary>
    /// The distance in bytes between the offsets of two reads in a row, a prime so that the offsets spread over the
    /// archive.
    /// </summary>
    private const int _offsetStride = 4099;

    /// <summary>
    /// Random bytes in both inputs make each file unreadable.
    /// </summary>
    [Test]
    public void RandomBytesAreUnreadable() =>
        Assert.That(
            () => Loader().Open(() => RandomStream(_archiveLength), () => RandomStream(_mappingsLength),
                _savedGameVersion, CancellationToken.None),
            Throws.TypeOf<GameFileException>()
                .With.Property(nameof(GameFileException.Archive)).EqualTo(GameFileState.Unreadable)
                .And.Property(nameof(GameFileException.Mappings)).EqualTo(GameFileState.Unreadable));

    /// <summary>
    /// A mapping file longer than the limit is unreadable, and nothing of it is read.
    /// </summary>
    [Test]
    public void OversizedMappingFileIsNotRead() {
        OversizedStream oversized = new();
        Assert.That(
            () => Loader().Open(() => RandomStream(_archiveLength), () => oversized, _savedGameVersion,
                CancellationToken.None),
            Throws.TypeOf<GameFileException>()
                .With.Property(nameof(GameFileException.Mappings)).EqualTo(GameFileState.Unreadable));
        Assert.That(oversized.Reads, Is.Zero);
    }

    /// <summary>
    /// Four threads that read one memory stream through a stream archive at once each get the bytes at their offsets.
    /// </summary>
    [Test]
    public async Task ConcurrentReadsGetTheirBytes() {
        byte[] bytes = RandomBytes(_archiveLength);
        using StreamArchive archive = new(new MemoryStream(bytes), CancellationToken.None);
        int[] mismatches = await ReadAtOnce(reader => CountMismatches(archive, bytes, reader));
        Assert.That(mismatches, Is.All.EqualTo(0));
    }

    /// <summary>
    /// Four threads that read one memory stream at once, each through an archive of its own of one stream source, each
    /// get the bytes at their offsets.
    /// </summary>
    [Test]
    public async Task ConcurrentArchivesOfOneSourceGetTheirBytes() {
        byte[] bytes = RandomBytes(_archiveLength);
        using StreamSource source = new(new MemoryStream(bytes), CancellationToken.None);
        int[] mismatches = await ReadAtOnce(reader => CountMismatches(source, bytes, reader));
        Assert.That(mismatches, Is.All.EqualTo(0));
    }

    /// <summary>
    /// Disposing an archive of a stream source leaves the source open: another archive of it, and one made after the
    /// disposal, still get the bytes at their offsets.
    /// </summary>
    [Test]
    public void DisposingAnArchiveLeavesItsSourceOpen() {
        byte[] bytes = RandomBytes(_archiveLength);
        using StreamSource source = new(new MemoryStream(bytes), CancellationToken.None);
        StreamArchive disposed = new(source);
        using StreamArchive kept = new(source);
        disposed.Dispose();
        using StreamArchive later = new(source);
        Assert.That(ReadMatches(kept, bytes, _offsetStride), Is.True);
        Assert.That(ReadMatches(later, bytes, _offsetStride), Is.True);
    }

    /// <summary>
    /// Disposing a stream source disposes its stream.
    /// </summary>
    [Test]
    public void DisposingASourceDisposesItsStream() {
        MemoryStream stream = new(RandomBytes(_mappingsLength));
        new StreamSource(stream, CancellationToken.None).Dispose();
        Assert.That(stream.CanRead, Is.False);
    }

    /// <summary>
    /// A character built from an empty row throws <see cref="KeyNotFoundException"/> that names the column it reads
    /// first.
    /// </summary>
    [Test]
    public void EmptyRowNamesTheMissingColumn() =>
        Assert.That(() => new CharacterData([]),
            Throws.TypeOf<KeyNotFoundException>().With.Message.Contains(CharacterColumns.OverrideNameTextId));

    /// <summary>
    /// A loader whose icon store is a folder in the temporary folder that nothing creates, because opening writes
    /// nothing.
    /// </summary>
    internal static GameFileLoader Loader() =>
        new(new FileIconStore(Path.Combine(Path.GetTempPath(), Path.GetRandomFileName())));

    /// <summary>
    /// <paramref name="length"/> random bytes from <see cref="_seed"/>.
    /// </summary>
    private static byte[] RandomBytes(int length) {
        byte[] bytes = new byte[length];
        new Random(_seed).NextBytes(bytes);
        return bytes;
    }

    /// <summary>
    /// A stream of <paramref name="length"/> random bytes.
    /// </summary>
    private static MemoryStream RandomStream(int length) => new(RandomBytes(length));

    /// <summary>
    /// Runs <paramref name="countMismatches"/> for each of <see cref="_readerCount"/> readers at once, each on a thread
    /// of its own, and returns the counts in the order of the readers.
    /// </summary>
    private static Task<int[]> ReadAtOnce(Func<int, int> countMismatches) =>
        Task.WhenAll(Enumerable.Range(0, _readerCount)
            .Select(reader => Task.Factory.StartNew(() => countMismatches(reader),
                CancellationToken.None, TaskCreationOptions.LongRunning, TaskScheduler.Default)));

    /// <summary>
    /// Makes <see cref="_readsPerReader"/> reads through an archive of its own of <paramref name="source"/> for the
    /// thread numbered <paramref name="reader"/>, disposes the archive and returns how many reads did not get the
    /// bytes of <paramref name="bytes"/> at their offset.
    /// </summary>
    private static int CountMismatches(StreamSource source, byte[] bytes, int reader) {
        using StreamArchive archive = new(source);
        return CountMismatches(archive, bytes, reader);
    }

    /// <summary>
    /// Makes <see cref="_readsPerReader"/> reads of <paramref name="archive"/> for the thread numbered
    /// <paramref name="reader"/> and returns how many did not get the bytes of <paramref name="bytes"/> at their
    /// offset.
    /// </summary>
    private static int CountMismatches(StreamArchive archive, byte[] bytes, int reader) =>
        Enumerable.Range(0, _readsPerReader)
            .Select(read => (reader + read * _readerCount) * _offsetStride % (bytes.Length - _readLength))
            .Count(offset => !ReadMatches(archive, bytes, offset));

    /// <summary>
    /// True when a read of <see cref="_readLength"/> bytes at <paramref name="offset"/> of <paramref name="archive"/>
    /// gets the same bytes as <paramref name="bytes"/> holds there.
    /// </summary>
    private static bool ReadMatches(StreamArchive archive, byte[] bytes, int offset) {
        byte[] buffer = new byte[_readLength];
        int read = archive.ReadAt(offset, buffer, 0, _readLength);
        return read == _readLength && buffer.AsSpan().SequenceEqual(bytes.AsSpan(offset, _readLength));
    }

    /// <summary>
    /// A stream that reports a length one byte above <see cref="GameFileLoader.MappingsLimit"/> and holds no bytes.
    /// It counts every seek and read made of it.
    /// </summary>
    private sealed class OversizedStream : Stream {
        /// <summary>The number of seeks and reads made of the stream.</summary>
        public int Reads { get; private set; }

        /// <inheritdoc/>
        public override bool CanRead => true;

        /// <inheritdoc/>
        public override bool CanSeek => true;

        /// <inheritdoc/>
        public override bool CanWrite => false;

        /// <inheritdoc/>
        public override long Length => GameFileLoader.MappingsLimit + 1;

        /// <inheritdoc/>
        public override long Position { get; set; }

        /// <summary>
        /// Does nothing: the stream is never written.
        /// </summary>
        public override void Flush() { }

        /// <summary>
        /// Counts the read and returns 0 bytes.
        /// </summary>
        public override int Read(byte[] buffer, int offset, int count) {
            Reads++;
            return 0;
        }

        /// <summary>
        /// Counts the seek and moves the position to <paramref name="offset"/>.
        /// </summary>
        public override long Seek(long offset, SeekOrigin origin) {
            Reads++;
            Position = offset;
            return Position;
        }

        /// <summary>
        /// Throws <see cref="NotSupportedException"/>: the stream is read-only.
        /// </summary>
        public override void SetLength(long value) => throw new NotSupportedException();

        /// <summary>
        /// Throws <see cref="NotSupportedException"/>: the stream is read-only.
        /// </summary>
        public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();
    }
}