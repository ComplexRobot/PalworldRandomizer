using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// The areas that a run may change and the characters that it may use: the members of each group whose setting is on,
/// except where the changed members say otherwise.
/// </summary>
public sealed class MemberChoices {
    /// <summary>The group of each area and each character.</summary>
    private readonly MemberGroups _groups;

    /// <summary>The names of the settings that are on, those of the groups among them.</summary>
    private readonly HashSet<string> _switchedOn;

    /// <summary>
    /// For each group, the members whose state is the opposite of its setting: areas by their
    /// <see cref="AreaData.Key"/> and characters by their internal name.
    /// </summary>
    private readonly IReadOnlyDictionary<string, string[]> _changedMembers;

    /// <summary>The internal names of the chosen characters, with case ignored.</summary>
    private readonly HashSet<string> _characters;

    /// <summary>
    /// Reads the choices from <paramref name="settings"/> and <paramref name="changedMembers"/>. A group without a
    /// setting is off. A changed member counts only under the group that <paramref name="groups"/> gives it.
    /// </summary>
    public MemberChoices(MemberGroups groups, SettingValues settings,
        IReadOnlyDictionary<string, string[]> changedMembers) {
        _groups = groups;
        _switchedOn = [.. settings.Values.Where(setting => setting.Value is true).Select(setting => setting.Key)];
        _changedMembers = changedMembers;
        _characters = [with(StringComparer.OrdinalIgnoreCase),
            .. groups.CharacterGroups.Where(character => IsOn(character.Value, character.Key))
                .Select(character => character.Key)];
    }

    /// <summary>Whether <paramref name="area"/> is chosen.</summary>
    public bool IsChosen(AreaData area) => IsOn(MemberGroups.GroupOf(area), area.Key);

    /// <summary>
    /// Whether the character <paramref name="name"/> is chosen, with case ignored. The placeholder <c>RowName</c> never
    /// is.
    /// </summary>
    public bool IsChosen(string name) => _characters.Contains(name);

    /// <summary>
    /// The chosen characters of <paramref name="group"/>, in the order of <see cref="MemberGroups.CharactersOf"/>.
    /// </summary>
    public IEnumerable<string> ChosenOf(string group) => _groups.CharactersOf(group).Where(IsChosen);

    /// <summary>Whether <paramref name="member"/> of <paramref name="group"/> is on.</summary>
    private bool IsOn(string group, string member) => _switchedOn.Contains(group)
        != (_changedMembers.TryGetValue(group, out string[]? changed) && changed.Contains(member));
}