using System.ComponentModel;
using Newtonsoft.Json;

namespace PalworldRandomizer.Core.Settings;

/// <summary>
/// Loads the settings of one area from its file and writes the file again on every change.
/// </summary>
public sealed class SettingsStore(ISettingsStorage storage) {
    /// <summary>
    /// Raised with the name of a settings file that could not be read, whose area then starts with its defaults.
    /// </summary>
    public event EventHandler<string>? Unreadable;

    /// <summary>
    /// The settings in the file <paramref name="name"/>, or the defaults when the file is missing or cannot be read.
    /// Every later change of a setting writes the file.
    /// </summary>
    public TArea Load<TArea>(string name) where TArea : class, INotifyPropertyChanged, new() {
        string? text = storage.Read(name);
        TArea area = text is null ? new() : Parse<TArea>(name, text);
        area.PropertyChanged += (_, _) => storage.Write(name, JsonConvert.SerializeObject(area, Formatting.Indented));
        return area;
    }

    /// <summary>
    /// The settings that <paramref name="text"/> holds. When it is not valid JSON, is empty or holds <c>null</c>,
    /// raises <see cref="Unreadable"/> with <paramref name="name"/> and returns the defaults.
    /// </summary>
    private TArea Parse<TArea>(string name, string text) where TArea : class, new() {
        try {
            return JsonConvert.DeserializeObject<TArea>(text)
                ?? throw new JsonSerializationException($"{name} holds no settings.");
        } catch (JsonException) {
            Unreadable?.Invoke(this, name);
            return new();
        }
    }
}