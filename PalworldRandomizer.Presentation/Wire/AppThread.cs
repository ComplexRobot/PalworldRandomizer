using PalworldRandomizer.Presentation.Errors;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The thread that the app runs on, taken from the synchronization context of the thread that makes it, which must
/// have one. Runs the work posted to it in order once the current turn of the thread ends, and reports each error of
/// that work to <paramref name="errors"/>.
/// </summary>
/// <param name="errors">The report that takes each error of the posted work.</param>
internal sealed class AppThread(IErrorReport errors) {
    /// <summary>
    /// The synchronization context of the thread.
    /// </summary>
    private readonly SynchronizationContext _context = SynchronizationContext.Current
        ?? throw new InvalidOperationException("The thread of the app has no synchronization context.");

    /// <summary>
    /// The scheduler that runs tasks through <see cref="_context"/>.
    /// </summary>
    private readonly TaskScheduler _scheduler = TaskScheduler.FromCurrentSynchronizationContext();

    /// <summary>
    /// Runs <paramref name="action"/> right away on the thread, and from any other thread posts it there.
    /// </summary>
    public void Run(Action action) {
        if (SynchronizationContext.Current == _context) {
            action();
            return;
        }

        Post(action);
    }

    /// <summary>
    /// Has the thread run <paramref name="action"/> once its current turn ends, after the work posted before it.
    /// </summary>
    public void Post(Action action) => _ = Task.Factory
        .StartNew(action, CancellationToken.None, TaskCreationOptions.None, _scheduler)
        .ContinueWith(task => task.Exception?.InnerExceptions.ToList().ForEach(errors.Report),
            CancellationToken.None, TaskContinuationOptions.OnlyOnFaulted, _scheduler);
}