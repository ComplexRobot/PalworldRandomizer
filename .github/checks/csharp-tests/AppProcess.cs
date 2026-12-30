using System.Diagnostics;
using System.IO.Pipes;
using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Desktop;

namespace CSharpTests;

/// <summary>
/// The app's process, which a test starts and speaks with as the page does. It ends with this object.
/// </summary>
internal sealed class AppProcess : IDisposable {
    /// <summary>The variable in which the page tells about .NET.</summary>
    public const string DotNetVariable = "PALWORLD_RANDOMIZER_DOTNET";

    /// <summary>
    /// How often a process has to get the .NET on which it runs as one to remove, so that its lines about that fill an
    /// output that nobody reads.
    /// </summary>
    public const int FillingCount = 3_000;

    /// <summary>The name of the file that stands for the .NET on which the process runs.</summary>
    private const string _markName = "mark";

    /// <summary>The time that a test gives the process to get on with its work.</summary>
    public static readonly TimeSpan WorkTime = TimeSpan.FromSeconds(1);

    /// <summary>The time in which a process of the app has to end.</summary>
    private static readonly TimeSpan _endLimit = TimeSpan.FromSeconds(10);

    /// <summary>The time in which the process has to answer and to read.</summary>
    private static readonly TimeSpan _limit = TimeSpan.FromSeconds(30);

    /// <summary>The process.</summary>
    private readonly Process _process;

    /// <summary>The temporary folder in which the process keeps its data. It goes with this object.</summary>
    public string DataFolder { get; } = Directory.CreateTempSubdirectory().FullName;

    /// <summary>The folder in which the process keeps the icons.</summary>
    public string ImagesFolder => Path.Combine(DataFolder, "Palworld-Randomizer", "Images");

    /// <summary>The path of the file that stands for the .NET on which the process runs.</summary>
    public string MarkPath => Path.Combine(DataFolder, _markName);

    /// <summary>
    /// Starts the process and waits for its first line.
    /// </summary>
    /// <param name="keptCount">
    /// How often the process gets the .NET on which it runs as one to remove. It keeps that and writes a line about it
    /// each time.
    /// </param>
    /// <param name="variables">Further environment variables of the process.</param>
    public AppProcess(int keptCount = 0, Dictionary<string, string>? variables = null) {
        File.WriteAllText(MarkPath, "");
        InstalledDotNets installed =
            new() { Used = _markName, Unneeded = [.. Enumerable.Repeat(_markName, keptCount)] };
        _process = Start(new(variables ?? []) {
            [DotNetVariable] = JsonSerializer.Serialize(installed),
            ["XDG_DATA_HOME"] = DataFolder,
        }, DataFolder);
        Assert.That(ReadLine(), Is.EqualTo("Ready"));
    }

    /// <summary>
    /// The path of the app's program.
    /// </summary>
    public static string ProgramPath() => typeof(HostPipe).Assembly.Location;

    /// <summary>
    /// Starts the app's program with the variables, in <paramref name="folder"/> or else in the present one.
    /// </summary>
    public static Process Start(Dictionary<string, string> variables, string folder = "") {
        ProcessStartInfo start = new("dotnet", [ProgramPath()]) {
            WorkingDirectory = folder,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
        };

        foreach ((string name, string value) in variables) {
            start.Environment[name] = value;
        }

        return Process.Start(start) ?? throw new InvalidOperationException("The program did not start.");
    }

    /// <summary>
    /// The line of a request to load the game files.
    /// </summary>
    public static string LoadLine(int request, string archive, string mappings) => JsonSerializer.Serialize(
        new { Kind = "Load", Request = request, SavedGameVersion = "", Archive = archive, Mappings = mappings });

    /// <summary>
    /// The line of a request to end the work on another one.
    /// </summary>
    public static string StopLine(int request) => JsonSerializer.Serialize(new { Kind = "Stop", Request = request });

    /// <summary>
    /// Sends the lines, and fails when the process does not read them in time.
    /// </summary>
    public void Send(params IReadOnlyCollection<string> lines) => Assert.That(
        Task.Run(() => _process.StandardInput.Write(string.Concat(lines.Select(line => $"{line}\n")))).Wait(_limit),
        "The process does not read its input.");

    /// <summary>
    /// Returns the next line that the process writes, or null when its output has ended. Fails when none comes in time.
    /// </summary>
    public string? ReadLine() => ReadLine(_process);

    /// <summary>
    /// Returns the next line that <paramref name="process"/> writes, as the other method of this name does.
    /// </summary>
    public static string? ReadLine(Process process) =>
        process.StandardOutput.ReadLineAsync().WaitAsync(_limit).GetAwaiter().GetResult();

    /// <summary>
    /// Waits until a process connects to <paramref name="pipe"/>, and fails when none does in time.
    /// </summary>
    public static void AssertConnects(NamedPipeServerStream pipe) =>
        Assert.That(pipe.WaitForConnectionAsync().Wait(_limit), "No process connects to the pipe.");

    /// <summary>
    /// Whether the process has loaded the library with that name.
    /// </summary>
    public bool HasLoaded(string library) => File.ReadLines($"/proc/{_process.Id}/maps")
        .Any(line => line.EndsWith($"/{library}.dll", StringComparison.Ordinal));

    /// <summary>
    /// Ends the input of the process.
    /// </summary>
    public void EndInput() => _process.StandardInput.Close();

    /// <summary>
    /// Waits for the end of the process and returns its exit code and what it wrote to its standard error. Fails when
    /// it does not end in time.
    /// </summary>
    public (int ExitCode, string Error) WaitForEnd() {
        AssertEnds(_process);
        return (_process.ExitCode, _process.StandardError.ReadToEnd());
    }

    /// <summary>
    /// Waits for the end of <paramref name="process"/>, and fails when it does not end in time.
    /// </summary>
    public static void AssertEnds(Process process) =>
        Assert.That(process.WaitForExit(_endLimit), "The process still runs.");

    /// <summary>
    /// Ends the process and deletes its data.
    /// </summary>
    public void Dispose() {
        _process.Kill();
        _process.WaitForExit();
        _process.Dispose();
        Directory.Delete(DataFolder, true);
    }
}