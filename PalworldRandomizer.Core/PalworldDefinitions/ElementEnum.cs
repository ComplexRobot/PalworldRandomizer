namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// The enum of the game with the element types. The mapping file lists its values in the order of the game.
/// </summary>
public static class ElementEnum {
    /// <summary>The name of the enum.</summary>
    public const string Name = "EPalElementType";
    /// <summary>The value that stands for no element type.</summary>
    public const string None = "None";
    /// <summary>The end of the name of the last value, which Unreal Engine adds and which is no element type.</summary>
    public const string End = "MAX";
    /// <summary>
    /// The property of the widget at <see cref="AssetPaths.ElementWidget"/> with the picture of each element type.
    /// </summary>
    public const string PictureMap = "IconMap";
}