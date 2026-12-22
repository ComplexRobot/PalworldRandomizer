using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The entry point of the app's .NET process, which the desktop host starts and talks to through the standard input
/// and output of this process. The standard error takes the phases of the start.
/// </summary>
internal static class Program {
    /// <summary>
    /// The environment variable that plants a fault for the trial's checks.
    /// </summary>
    private const string _faultVariable = "TRIAL_FAULT";

    /// <summary>
    /// The fault that leaves this process behind once the host is gone.
    /// </summary>
    private const string _stayFault = "app-process-stays";

    /// <summary>
    /// Starts the app with its settings in files and its errors in <c>error-log.txt</c> on a thread with a
    /// synchronization context, draws the window through the host and carries the messages until the host is gone.
    /// </summary>
    private static void Main() {
        EndPhase("AppMainStarted");
        AsyncContext.Run(() => {
            HostChannel channel = new(Console.OpenStandardInput(), Console.OpenStandardOutput());
            StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog(),
                channel);
            RendererLink link = new(started, channel.Apply);
            link.Draw();
            EndPhase("AppStarted");
            return channel.CarryAsync(link);
        });

        if (Environment.GetEnvironmentVariable(_faultVariable) == _stayFault) {
            Thread.Sleep(Timeout.Infinite);
        }
    }

    /// <summary>
    /// Writes <paramref name="phase"/> of the start as ended now, in milliseconds since 1970.
    /// </summary>
    private static void EndPhase(string phase) =>
        Console.Error.WriteLine($"Phase {phase} {TimeProvider.System.GetUtcNow().ToUnixTimeMilliseconds()}");
}