using System.Collections.Concurrent;

namespace ServicesTests;

/// <summary>
/// A synchronization context that keeps the work posted to it, from any thread, until the test runs it.
/// </summary>
internal sealed class QueuedContext : SynchronizationContext {
    /// <summary>
    /// The posted work, in its order.
    /// </summary>
    private readonly ConcurrentQueue<(SendOrPostCallback Callback, object? State)> _work = new();

    /// <summary>
    /// The synchronization context of the thread that <see cref="Enter"/> replaced.
    /// </summary>
    private SynchronizationContext? _earlierContext;

    /// <summary>
    /// Makes this the synchronization context of the thread.
    /// </summary>
    public void Enter() {
        _earlierContext = Current;
        SetSynchronizationContext(this);
    }

    /// <summary>
    /// Gives the thread back the synchronization context that <see cref="Enter"/> replaced.
    /// </summary>
    public void Leave() => SetSynchronizationContext(_earlierContext);

    /// <inheritdoc/>
    public override void Post(SendOrPostCallback callback, object? state) => _work.Enqueue((callback, state));

    /// <summary>
    /// Runs the posted work, and the work that it posts, until none is left.
    /// </summary>
    public void RunAll() {
        while (_work.TryDequeue(out (SendOrPostCallback Callback, object? State) item)) {
            item.Callback(item.State);
        }
    }
}