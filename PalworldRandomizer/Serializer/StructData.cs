using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Objects.UObject;

namespace PalworldRandomizer.Serializer;

/// <summary>
/// Base class for types whose properties are read from the property list of a data table row.
/// </summary>
public abstract class StructData {
    /// <summary>
    /// Returns the property whose name equals <paramref name="name"/>, ignoring case, or null when there is none.
    /// </summary>
    protected static FPropertyTag FindProp(List<FPropertyTag> properties, string name)
        => properties.Find(p => string.Equals(p.Name.Text, name, StringComparison.OrdinalIgnoreCase))!;

    /// <summary>
    /// Returns the text of <paramref name="fName"/>, or null when it is None.
    /// </summary>
    protected static string? NullCheck(FName fName) => fName.IsNone ? null : fName.Text;
}