using System.Diagnostics;
using System.IO.Pipes;
using System.Runtime.Versioning;
using NUnit.Framework;
using PalworldRandomizer.Desktop;

namespace CSharpTests;

/// <summary>
/// Tests of the pipe between the app's process that a developer starts and the copy of it that the page starts.
/// </summary>
public sealed class HostPipeTests {
    /// <summary>
    /// The time in which a process has to end.
    /// </summary>
    private static readonly TimeSpan _limit = TimeSpan.FromSeconds(10);

    /// <summary>
    /// The copy hands over what the page told about .NET, passes on what both sides write and ends with the pipe.
    /// </summary>
    [Test]
    public void TheCopyPassesOnWhatBothSidesWrite() {
        const string name = "PalworldRandomizerTest";
        using NamedPipeServerStream pipe = new(name, PipeDirection.InOut, 1, PipeTransmissionMode.Byte,
            PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly);
        using Process copy = AppProcess.Start(new() {
            [AppProcess.DotNetVariable] = "installed",
            ["PALWORLD_RANDOMIZER_PIPE"] = name,
        });

        try {
            pipe.WaitForConnection();
            using BinaryReader reader = new(pipe);
            using BinaryWriter writer = new(pipe);
            Assert.That(reader.ReadString(), Is.EqualTo("installed"));
            writer.Write("Ready\n"u8);
            Assert.That(copy.StandardOutput.ReadLine(), Is.EqualTo("Ready"));
            copy.StandardInput.Write("?");
            copy.StandardInput.Flush();
            Assert.That(reader.ReadByte(), Is.EqualTo((byte)'?'));
            pipe.Disconnect();
            Assert.That(copy.WaitForExit(_limit), "The copy still runs.");
        } finally {
            copy.Kill();
        }

        Assert.That(copy.ExitCode, Is.Zero);
    }

    /// <summary>
    /// A process without a page opens the host beside it, answers the requests of its page through the copy and ends
    /// with it. A script stands for the host and starts the copy as the page does.
    /// </summary>
    [Test]
    [SupportedOSPlatform("linux")]
    public void AProcessWithoutAPageOpensTheHost() {
        string host = HostPipe.HostStart("").FileName;
        const string installed = """{"Used":null,"Unneeded":[]}""";
        File.WriteAllText(host,
            $"#!/bin/sh\n{AppProcess.DotNetVariable}='{installed}' exec dotnet '{AppProcess.ProgramPath()}'\n");
        File.SetUnixFileMode(host, UnixFileMode.UserRead | UnixFileMode.UserExecute);

        try {
            using Process program = AppProcess.Start([]);

            try {
                Assert.That(AppProcess.ReadLine(program), Is.EqualTo("Ready"));
                program.StandardInput.WriteLine(AppProcess.LoadLine(1, "missing", "missing"));
                Assert.That(AppProcess.ReadLine(program), Is.EqualTo("""{"Kind":"Testing","Request":1}"""));
                Assert.That(AppProcess.ReadLine(program), Does.StartWith("""{"Kind":"Refused","Request":1,"""));
                program.StandardInput.Close();
                Assert.That(program.WaitForExit(_limit), "The process still runs.");
            } finally {
                program.Kill();
            }

            Assert.That(program.ExitCode, Is.Zero);
        } finally {
            File.Delete(host);
        }
    }

    /// <summary>
    /// The host does not hand the code for Hot Reload to the copy.
    /// </summary>
    [Test]
    public void TheHostGetsNoCodeForHotReload() {
        const string hooks = "DOTNET_STARTUP_HOOKS";
        Environment.SetEnvironmentVariable(hooks, "hook.dll");

        try {
            Assert.That(HostPipe.HostStart("name").Environment.Keys, Does.Not.Contain(hooks));
        } finally {
            Environment.SetEnvironmentVariable(hooks, null);
        }
    }
}