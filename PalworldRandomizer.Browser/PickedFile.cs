using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Browser;

/// <summary>
/// A game file that the user picked, read from the disk through the page.
/// </summary>
/// <param name="files">The object of the page that holds the picked files by their names.</param>
/// <param name="name">The name of this file.</param>
/// <param name="length">The number of bytes of this file.</param>
internal sealed class PickedFile(JSObject files, string name, long length) : IFileSource {
    /// <inheritdoc/>
    public long Length => length;

    /// <summary>
    /// A stream over the file named <paramref name="name"/> among the picked <paramref name="files"/>. Throws
    /// <see cref="IOException"/> when the browser no longer finds the file.
    /// </summary>
    public static PieceStream Open(JSObject files, string name) =>
        new(new PickedFile(files, name, ResultOf(PageFunctions.FileLength(files, name))));

    /// <summary>
    /// Returns the <paramref name="count"/> bytes that start at <paramref name="position"/>. Throws
    /// <see cref="IOException"/> when the browser does not give them, as after a change of the file, and
    /// <see cref="OperationCanceledException"/> once <paramref name="stop"/> is signaled. The page then still fills the
    /// array of the read that nobody waits for, so no other read may use that array.
    /// </summary>
    public byte[] Read(long position, int count, CancellationToken stop) {
        byte[] bytes = new byte[count];
        Task<int> reading = PageFunctions.ReadFile(files, name, position, bytes);
        Task.WaitAny([reading], stop);
        int read = ResultOf(reading);
        return read == count
            ? bytes
            : throw new EndOfStreamException($"The browser gave {read} of {count} bytes at {position} of '{name}'.");
    }

    /// <summary>
    /// Waits for the answer of the page and returns it. Throws <see cref="IOException"/> when the page failed.
    /// </summary>
    private static Result ResultOf<Result>(Task<Result> answer) {
        try {
            return answer.GetAwaiter().GetResult();
        } catch (JSException failure) {
            throw new IOException(failure.Message, failure);
        }
    }
}