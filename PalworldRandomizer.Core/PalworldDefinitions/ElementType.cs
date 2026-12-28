namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// An element type of the game.
/// </summary>
/// <param name="Name">
/// Its value in the columns with the element types, which also ends the name of the row with its word. The value is not
/// always the English word: Leaf is Grass, for example.
/// </param>
/// <param name="PictureName">The name of the texture with its colored picture.</param>
public sealed record ElementType(string Name, string PictureName) {
    /// <summary>The value in the columns with the element types that stands for no element type.</summary>
    public const string None = "None";

    /// <summary>The folder in the archive with the pictures of the element types.</summary>
    private const string _pictureFolder = "Pal/Content/Pal/Texture/UI/InGame/";

    /// <summary>
    /// Every element type, in the order of the game. The numbers of the pictures have another order.
    /// </summary>
    public static IReadOnlyList<ElementType> All { get; } = Array.AsReadOnly<ElementType>([
        new("Normal", "T_Icon_element_s_00"),
        new("Fire", "T_Icon_element_s_01"),
        new("Water", "T_Icon_element_s_02"),
        new("Leaf", "T_Icon_element_s_04"),
        new("Electricity", "T_Icon_element_s_03"),
        new("Ice", "T_Icon_element_s_08"),
        new("Earth", "T_Icon_element_s_07"),
        new("Dark", "T_Icon_element_s_05"),
        new("Dragon", "T_Icon_element_s_06"),
    ]);

    /// <summary>The path of the colored picture in the archive.</summary>
    public string PicturePath => $"{_pictureFolder}{PictureName}{UnrealNames.PackageExtension}";
}