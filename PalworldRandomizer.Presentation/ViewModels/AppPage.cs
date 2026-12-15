using FluentIcons.Common;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// One page of the app that the New Tab page offers: the keys of its name and description texts and its symbol.
/// </summary>
public sealed record AppPage(string NameKey, string DescriptionKey, Symbol Symbol) {
    /// <summary>
    /// The page Pal Spawn Randomizer Settings.
    /// </summary>
    public static readonly AppPage RandomizerSettings =
        new("RandomizerSettingsPageName", "RandomizerSettingsPageDescription", Symbol.Options);

    /// <summary>
    /// The page Pal Spawn Randomizer Generate.
    /// </summary>
    public static readonly AppPage RandomizerGenerate =
        new("RandomizerGeneratePageName", "RandomizerGeneratePageDescription", Symbol.ArrowShuffle);

    /// <summary>
    /// The page Pal Spawn Editor.
    /// </summary>
    public static readonly AppPage SpawnEditor = new("SpawnEditorPageName", "SpawnEditorPageDescription", Symbol.Code);

    /// <summary>
    /// The page Settings.
    /// </summary>
    public static readonly AppPage Settings = new("SettingsPageName", "SettingsPageDescription", Symbol.Settings);

    /// <summary>
    /// Every page of the app in the order the New Tab page offers them.
    /// </summary>
    public static readonly IReadOnlyList<AppPage> All = [RandomizerSettings, RandomizerGenerate, SpawnEditor, Settings];
}