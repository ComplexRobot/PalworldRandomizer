using System.ComponentModel;
using System.Runtime.CompilerServices;

namespace PalworldRandomizer.Core.Settings;

/// <summary>
/// The settings of one area, which report each change.
/// </summary>
public abstract class SettingsArea : INotifyPropertyChanged {
    /// <inheritdoc/>
    public event PropertyChangedEventHandler? PropertyChanged;

    /// <summary>
    /// Stores <paramref name="value"/> in <paramref name="field"/> and reports the change when it differs.
    /// </summary>
    protected void Set<TValue>(ref TValue field, TValue value, [CallerMemberName] string name = "") {
        if (!EqualityComparer<TValue>.Default.Equals(field, value)) {
            field = value;
            PropertyChanged?.Invoke(this, new(name));
        }
    }
}