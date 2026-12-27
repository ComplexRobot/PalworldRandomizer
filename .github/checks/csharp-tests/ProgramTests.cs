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
        using AppProcess app = new(AppProcess.FillingCount, new() {
            ["DOTNET_ThreadPool_ForceMinWorkerThreads"] = "1",
            ["DOTNET_ThreadPool_ForceMaxWorkerThreads"] = "1",
        });
        // The work fills the output within this time and then hangs.
        Thread.Sleep(AppProcess.WorkTime);
        app.EndInput();
        Assert.That(app.WaitForEnd().ExitCode, Is.Zero);
    }
}