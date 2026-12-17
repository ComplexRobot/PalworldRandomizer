namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// An extension method on any object, which the trial calls through <c>this.</c>.
/// </summary>
public static class ObjectTypeNames {
    /// <summary>
    /// The length of the name of the value's type.
    /// </summary>
    public static int NameLength(this object value) => value.GetType().Name.Length;
}