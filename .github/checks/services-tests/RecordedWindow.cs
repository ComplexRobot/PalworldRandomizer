using PalworldRandomizer.Presentation.Startup;

namespace ServicesTests;

/// <summary>
/// A host's window that notes the calls it takes.
/// </summary>
internal sealed class RecordedWindow : IHostWindow {
    /// <summary>
    /// The names of the methods called so far, in their order.
    /// </summary>
    public List<string> Calls { get; } = [];

    /// <inheritdoc/>
    public bool IsMaximized { get; set; }

    /// <inheritdoc/>
    public void Minimize() => Calls.Add(nameof(Minimize));

    /// <inheritdoc/>
    public void Close() => Calls.Add(nameof(Close));
}