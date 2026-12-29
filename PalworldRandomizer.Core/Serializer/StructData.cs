using System.IO;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.Utils;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Base class for types whose properties are read from the property list of a data table row.
/// </summary>
public abstract class StructData {
    /// <summary>
    /// Returns the property whose name equals <paramref name="name"/>, ignoring case. Throws
    /// <see cref="KeyNotFoundException"/> when the row has no such column and <see cref="InvalidDataException"/> when
    /// the column has no value, each naming the column.
    /// </summary>
    protected static FPropertyTag FindProp(List<FPropertyTag> properties, string name) {
        FPropertyTag property = FindPropOrNull(properties, name)
            ?? throw new KeyNotFoundException($"The row has no column '{name}'.");

        if (property.Tag is null) {
            throw new InvalidDataException($"The column '{name}' has no value.");
        }

        return property;
    }

    /// <summary>
    /// Returns the enum value in the column <paramref name="name"/>, ignoring case and without the enum type prefix, or
    /// null when the row has no such column or no enum value there.
    /// </summary>
    protected static string? FindEnumText(List<FPropertyTag> properties, string name) =>
        FindPropOrNull(properties, name)?.Tag is EnumProperty property ? EnumText(property) : null;

    /// <summary>
    /// Returns the enum value of <paramref name="property"/> without the enum type prefix.
    /// </summary>
    internal static string EnumText(EnumProperty property) => property.Value.Text.SubstringAfterLast(':');

    /// <summary>
    /// Returns the whole number in each column whose name begins with <paramref name="start"/>, ignoring case, by the
    /// rest of the name and in the order of the columns. A column without a whole number is left out.
    /// </summary>
    protected static IReadOnlyDictionary<string, int> FindNumbers(List<FPropertyTag> properties, string start) =>
        properties.Where(property => property.Tag is IntProperty
            && property.Name.Text.StartsWith(start, StringComparison.OrdinalIgnoreCase))
            .DistinctBy(property => property.Name.Text)
            .ToDictionary(property => property.Name.Text[start.Length..],
                property => ((IntProperty)property.Tag!).Value);

    /// <summary>
    /// Returns the property whose name equals <paramref name="name"/>, ignoring case, or null when the row has none.
    /// </summary>
    private static FPropertyTag? FindPropOrNull(List<FPropertyTag> properties, string name) =>
        properties.Find(property => string.Equals(property.Name.Text, name, StringComparison.OrdinalIgnoreCase));

    /// <summary>
    /// Returns the text of <paramref name="fName"/>, or null when it is None.
    /// </summary>
    protected static string? NullCheck(FName fName) => fName.IsNone ? null : fName.Text;
}