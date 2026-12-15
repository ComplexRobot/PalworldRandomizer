using System.Globalization;
using Avalonia.Data.Converters;

namespace PalworldRandomizer.Views;

/// <summary>
/// Tells whether all values of a multi-binding are the same object.
/// </summary>
public sealed class SameObjectConverter : IMultiValueConverter {
    /// <summary>
    /// True when every one of <paramref name="values"/> is the same object as the first.
    /// </summary>
    public object? Convert(IList<object?> values, Type targetType, object? parameter, CultureInfo culture) =>
        values.All(value => ReferenceEquals(value, values[0]));
}