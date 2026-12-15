namespace PalworldRandomizer.Core.Randomizer;

/// <summary>Gives out the settings of the randomizer as the settings metadata describes them.</summary>
public interface ISettingsMetadata {
    /// <summary>Returns a new set of setting values in which every setting has its default value.</summary>
    SettingValues Defaults();
}