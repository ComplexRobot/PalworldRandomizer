namespace PalworldRandomizer.Linux;

/// <summary>
/// Reads the app icon and the flag pictures from the shared folder's pictures, which the project file copies into the
/// folder <see cref="Folder"/> beside the executable.
/// </summary>
internal static class PictureLoader {
    /// <summary>
    /// The folder beside the executable that holds the pictures.
    /// </summary>
    private const string Folder = "Resources";

    /// <summary>
    /// The file of the app icon in <see cref="Folder"/>.
    /// </summary>
    private const string AppIconFile = "icon.ico";

    /// <summary>
    /// The folder in <see cref="Folder"/> that holds the flag pictures.
    /// </summary>
    private const string FlagFolder = "Flags";

    /// <summary>
    /// The ending of the name of each flag picture.
    /// </summary>
    private const string FlagEnding = ".png";

    /// <summary>
    /// The app icon.
    /// </summary>
    /// <exception cref="GLib.GException">GTK could not read the file.</exception>
    public static Gdk.Texture AppIcon() => Load(Path.Combine(Folder, AppIconFile));

    /// <summary>
    /// The flag picture of the country <paramref name="countryCode"/>.
    /// </summary>
    /// <exception cref="GLib.GException">GTK could not read the file.</exception>
    public static Gdk.Texture Flag(string countryCode) =>
        Load(Path.Combine(Folder, FlagFolder, countryCode + FlagEnding));

    /// <summary>
    /// The picture in the file at <paramref name="path"/>, relative to the folder of the executable.
    /// </summary>
    /// <exception cref="GLib.GException">GTK could not read the file.</exception>
    private static Gdk.Texture Load(string path) =>
        Gdk.Texture.NewFromFilename(Path.Combine(AppContext.BaseDirectory, path));
}