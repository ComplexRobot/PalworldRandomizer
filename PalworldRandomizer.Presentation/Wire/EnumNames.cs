namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The name that the messages between presentation and a renderer give each value of an enum, and the value of each
/// name. The names are listed by hand, so that they hold also where trimming removed what reflection reads.
/// </summary>
/// <typeparam name="TEnum">The enum.</typeparam>
/// <param name="names">The name of each value.</param>
internal sealed class EnumNames<TEnum>(IReadOnlyDictionary<TEnum, string> names) where TEnum : struct, Enum {
    /// <summary>
    /// The name of each value.
    /// </summary>
    private readonly IReadOnlyDictionary<TEnum, string> _names = names;

    /// <summary>
    /// The value of each name.
    /// </summary>
    private readonly IReadOnlyDictionary<string, TEnum> _values =
        names.ToDictionary(static pair => pair.Value, static pair => pair.Key);

    /// <summary>
    /// The name of <paramref name="value"/>.
    /// </summary>
    public string Name(TEnum value) => _names[value];

    /// <summary>
    /// The names of the values that <paramref name="includes"/> gives true for.
    /// </summary>
    public IReadOnlyList<string> Names(Func<TEnum, bool> includes) =>
        [.. _names.Where(pair => includes(pair.Key)).Select(static pair => pair.Value)];

    /// <summary>
    /// Whether a value has the name <paramref name="name"/>, and that value as <paramref name="value"/>.
    /// </summary>
    public bool TryValue(string name, out TEnum value) => _values.TryGetValue(name, out value);
}