namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// The value of each randomizer setting by its internal name. The randomizer reads the values, and the output log and
/// the generation data hold them as JSON with the weights of <see cref="WithRaisedWeights"/>.
/// </summary>
/// <param name="values">
/// The value of each setting by internal name: a <see cref="bool"/>, an <see cref="int"/>, a <see cref="decimal"/>, a
/// <see cref="string"/> or an <see cref="int"/> array.
/// </param>
public sealed class SettingValues(Dictionary<string, object> values) {
    /// <summary>The value of each setting by internal name, in the order the settings were added.</summary>
    public IReadOnlyDictionary<string, object> Values => values;

    /// <summary>The value of the setting <paramref name="name"/>, whose type is bool.</summary>
    public bool Bool(string name) => (bool)values[name];

    /// <summary>The value of the setting <paramref name="name"/>, whose type is int.</summary>
    public int Int(string name) => (int)values[name];

    /// <summary>The value of the setting <paramref name="name"/>, whose type is decimal.</summary>
    public decimal Decimal(string name) => (decimal)values[name];

    /// <summary>The stored text of the setting <paramref name="name"/>, whose type is choice.</summary>
    public string Choice(string name) => (string)values[name];

    /// <summary>The value of the setting <paramref name="name"/>, whose type is int list.</summary>
    public int[] IntList(string name) => (int[])values[name];

    /// <summary>Replaces the value of the setting <paramref name="name"/> with <paramref name="value"/>.</summary>
    public void Set(string name, object value) => values[name] = value;

    /// <summary>
    /// Returns a copy in which each weight in <c>WeightCustom</c> is at least 1. The copy keeps the weights when a
    /// generation does not use them, which is when <c>WeightTypeCustom</c> is off or <c>MethodNone</c> is on.
    /// </summary>
    public SettingValues WithRaisedWeights() {
        SettingValues copy = new(values.ToDictionary());

        if (Bool(SettingNames.WeightTypeCustom) && !Bool(SettingNames.MethodNone)) {
            copy.Set(SettingNames.WeightCustom,
                IntList(SettingNames.WeightCustom).Select(x => Math.Max(1, x)).ToArray());
        }

        return copy;
    }

    /// <summary>
    /// The egg respawn time in minutes: <c>EggRespawnHours</c> times 60 plus <c>EggRespawnMinutes</c> plus
    /// <c>EggRespawnSeconds</c> divided by 60, each counted as at least 0.
    /// </summary>
    public float EggRespawnTime() => Math.Max(0, Int(SettingNames.EggRespawnHours)) * 60
        + Math.Max(0, Int(SettingNames.EggRespawnMinutes)) + Math.Max(0, Int(SettingNames.EggRespawnSeconds)) / 60.0f;
}