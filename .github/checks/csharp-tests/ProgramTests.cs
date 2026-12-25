using System.Diagnostics;
using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.AppProcess;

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
        const string mark = "mark";
        const int lineCount = 3_000;
        string folder = Directory.CreateTempSubdirectory().FullName;
        File.WriteAllText(Path.Combine(folder, mark), "");
        InstalledDotNets installed = new() { Used = mark, Unneeded = [.. Enumerable.Repeat(mark, lineCount)] };
        using Process process = new();
        process.StartInfo = new("dotnet", [typeof(InstalledDotNets).Assembly.Location]) {
            WorkingDirectory = folder,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            Environment = {
                ["PALWORLD_RANDOMIZER_DOTNET"] = JsonSerializer.Serialize(installed),
                ["DOTNET_ThreadPool_ForceMinWorkerThreads"] = "1",
                ["DOTNET_ThreadPool_ForceMaxWorkerThreads"] = "1",
            },
        };
        _ = process.Start();

        try {
            Assert.That(process.StandardOutput.ReadLine(), Is.EqualTo("Ready"));
            // The work fills the output within this time and then hangs.
            Thread.Sleep(TimeSpan.FromSeconds(1));
            process.StandardInput.Close();
            Assert.That(process.WaitForExit(TimeSpan.FromSeconds(10)), "The process still runs.");
        } finally {
            process.Kill();
            process.WaitForExit();
            Directory.Delete(folder, true);
        }

        Assert.That(process.ExitCode, Is.Zero);
    }
}