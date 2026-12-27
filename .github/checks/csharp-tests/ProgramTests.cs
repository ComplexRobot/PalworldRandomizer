using NUnit.Framework;

namespace CSharpTests;

/// <summary>
/// The test of when the app's process ends, on one that the test starts.
/// </summary>
public sealed class ProgramTests {
    /// <summary>
    /// The process ends with its standard input while the one thread of its thread pool hangs: it writes more lines
    /// about a .NET that stays than fit into the output, which nobody reads.
    /// </summary>
    [Test]
    public void TheProcessEndsWithItsInputWhileItsWorkHangs() {
        const int lineCount = 3_000;
        using AppProcess app = new(lineCount, new() {
            ["DOTNET_ThreadPool_ForceMinWorkerThreads"] = "1",
            ["DOTNET_ThreadPool_ForceMaxWorkerThreads"] = "1",
        });
        // The work fills the output within this time and then hangs.
        Thread.Sleep(TimeSpan.FromSeconds(1));
        app.EndInput();
        Assert.That(app.WaitForEnd().ExitCode, Is.Zero);
    }
}