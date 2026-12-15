using System.IO;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Objects.UObject;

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
        FPropertyTag property = properties.Find(
                p => string.Equals(p.Name.Text, name, StringComparison.OrdinalIgnoreCase))
            ?? throw new KeyNotFoundException($"The row has no column '{name}'.");

        if (property.Tag is null) {
            throw new InvalidDataException($"The column '{name}' has no value.");
        }

        return property;
    }

    /// <summary>
    /// Returns the text of <paramref name="fName"/>, or null when it is None.
    /// </summary>
    protected static string? NullCheck(FName fName) => fName.IsNone ? null : fName.Text;
}