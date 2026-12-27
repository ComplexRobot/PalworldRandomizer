namespace CSharpTests;

/// <summary>
/// The stream of a game file in memory, which can fail or hang at a read as a file on a disk can.
/// </summary>
/// <param name="content">The bytes of the file.</param>
internal sealed class GameFileStream(byte[] content) : MemoryStream(content) {
    /// <summary>
    /// Runs before each read with its number, counted from 1. The read waits for the task and fails with it.
    /// </summary>
    public Func<int, Task> BeforeRead { get; init; } = _ => Task.CompletedTask;

    /// <summary>
    /// How many bytes more than it gives the file claims to have.
    /// </summary>
    public int MissingBytes { get; init; }

    /// <summary>The number of reads so far.</summary>
    public int Reads { get; private set; }

    /// <summary>Whether the stream was closed.</summary>
    public bool IsClosed => !CanRead;

    /// <inheritdoc/>
    public override long Length => base.Length + MissingBytes;

    /// <inheritdoc/>
    public override async Task<int> ReadAsync(byte[] buffer, int offset, int count,
        CancellationToken cancellationToken) {
        Reads++;
        await BeforeRead(Reads);
        return Read(buffer, offset, count);
    }
}