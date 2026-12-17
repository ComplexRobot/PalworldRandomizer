namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The names of the icons that an icon store holds, read from the store on the first <see cref="Contains"/> and kept
/// up to date by <see cref="Add"/> after that. Any thread may call it.
/// </summary>
/// <param name="readNames">Reads the names of all icons from the store. Blocks until the store answers.</param>
public sealed class KnownIconNames(Func<IEnumerable<string>> readNames) {
    /// <summary>
    /// Guards <see cref="_names"/>.
    /// </summary>
    private readonly Lock _namesLock = new();

    /// <summary>
    /// The names the store holds. Null until the first <see cref="Contains"/>.
    /// </summary>
    private HashSet<string>? _names;

    /// <summary>
    /// True when the store holds an icon named <paramref name="name"/>. The first call reads the names from the store.
    /// </summary>
    public bool Contains(string name) {
        lock (_namesLock) {
            _names ??= [.. readNames()];
            return _names.Contains(name);
        }
    }

    /// <summary>
    /// Adds <paramref name="name"/> once the store has written an icon of that name. Does nothing before the first
    /// <see cref="Contains"/>, which reads every name from the store.
    /// </summary>
    public void Add(string name) {
        lock (_namesLock) {
            _names?.Add(name);
        }
    }
}