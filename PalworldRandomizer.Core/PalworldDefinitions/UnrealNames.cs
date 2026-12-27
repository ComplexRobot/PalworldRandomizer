namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// Names, prefixes and suffixes that Unreal Engine gives to rows, values and objects of an asset.
/// </summary>
public static class UnrealNames {
    /// <summary>The name Unreal uses for the row name of a data table.</summary>
    public const string RowName = "RowName";
    /// <summary>The name value that stands for no name.</summary>
    public const string None = "None";
    /// <summary>The suffix of the name of a blueprint's generated class.</summary>
    public const string ClassSuffix = "_C";
    /// <summary>The prefix of the name of a class's default object.</summary>
    public const string DefaultObjectPrefix = "Default__";
    /// <summary>The prefix of the name of a blueprint.</summary>
    public const string BlueprintPrefix = "BP_";
    /// <summary>The suffix of the name of a component template that a blueprint declares.</summary>
    public const string GeneratedVariableSuffix = "_GEN_VARIABLE";
    /// <summary>The placeholder text that a text table holds in place of a translated text.</summary>
    public const string PlaceholderText = "en_text";
    /// <summary>The file extension of an Unreal package.</summary>
    public const string PackageExtension = ".uasset";
}