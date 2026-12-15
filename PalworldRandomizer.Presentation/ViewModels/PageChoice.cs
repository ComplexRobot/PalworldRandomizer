using FluentIcons.Common;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// One page as the New Tab page offers it, with its name and description in the current language and its symbol.
/// </summary>
public sealed record PageChoice(AppPage AppPage, string Name, string Description, Symbol Symbol);