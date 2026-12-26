using System.Diagnostics;
using System.IO.Pipes;

namespace PalworldRandomizer.Desktop;

/// <summary>
/// The pipe between the process that a developer starts and the copy of it that the page of the desktop host starts.
/// The first one opens the host and does the work, because a debugger follows only the process that it started. The
/// copy passes on what the page and the first one send each other, so that the page needs to know nothing of this.
/// Only the present user can open the pipe.
/// </summary>
public static class HostPipe {
    /// <summary>
    /// The environment variable that hands the name of the pipe through the host to the copy.
    /// </summary>
    private const string _nameVariable = "PALWORLD_RANDOMIZER_PIPE";

    /// <summary>
    /// The environment variable through which Visual Studio loads its code for Hot Reload into a .NET process.
    /// </summary>
    private const string _startupHooks = "DOTNET_STARTUP_HOOKS";

    /// <summary>
    /// How both processes open the pipe.
    /// </summary>
    private const PipeOptions _options = PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly;

    /// <summary>
    /// Opens the host that the build put beside the program, and calls <paramref name="work"/> with what the page tells
    /// about .NET, what it sends and where it reads the answers. Returns when the work does. Ends the process when the
    /// user closes the host, also before its page started the copy.
    /// </summary>
    public static void OpenHost(Action<string, Stream, Stream> work) {
        string name = Guid.NewGuid().ToString();
        using NamedPipeServerStream pipe = new(name, PipeDirection.InOut, 1, PipeTransmissionMode.Byte, _options);
        using Process host = new() { StartInfo = HostStart(name), EnableRaisingEvents = true };
        host.Exited += (_, _) => Environment.Exit(0);
        _ = host.Start();
        pipe.WaitForConnection();
        using BinaryReader reader = new(pipe);
        work(reader.ReadString(), pipe, pipe);
    }

    /// <summary>
    /// How to start the host whose page starts the copy with the pipe <paramref name="pipeName"/>. The system ends the
    /// host with this process, also when a debugger kills it, but macOS cannot do that. The host gets no code for Hot
    /// Reload, because the copy would answer Visual Studio in the place of this process.
    /// </summary>
    public static ProcessStartInfo HostStart(string pipeName) {
        string ending = OperatingSystem.IsWindows() ? ".exe" : "";
        ProcessStartInfo start = new(Path.Combine(AppContext.BaseDirectory, $"PalworldRandomizer{ending}"));
        start.Environment[_nameVariable] = pipeName;
        _ = start.Environment.Remove(_startupHooks);

        if (OperatingSystem.IsWindows() || OperatingSystem.IsLinux()) {
            start.KillOnParentExit = true;
        }

        return start;
    }

    /// <summary>
    /// Sends <paramref name="installed"/>, what the page tells about .NET, to the process that opened the host, and
    /// then passes on what the page and that process write, until one of them ends. Returns false at once when a user
    /// started the host, which then has no pipe.
    /// </summary>
    public static bool PassOn(string installed) {
        if (Environment.GetEnvironmentVariable(_nameVariable) is not string name) {
            return false;
        }

        using NamedPipeClientStream pipe = new(".", name, PipeDirection.InOut, _options);
        // The pipe is there before the host, so that a wait for it would be in vain.
        pipe.Connect(0);
        using BinaryWriter writer = new(pipe);
        writer.Write(installed);
        _ = Task.WaitAny(
            Task.Run(() => Console.OpenStandardInput().CopyTo(pipe)),
            Task.Run(() => pipe.CopyTo(Console.OpenStandardOutput())));
        return true;
    }
}