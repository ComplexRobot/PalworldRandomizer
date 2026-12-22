namespace PalworldRandomizer.NeoHost.Splash;

/// <summary>
/// The files of the splash's picture.
/// </summary>
internal static class SplashPicture {
    /// <summary>
    /// The bytes of the file with <paramref name="name"/> in the resources of the host.
    /// </summary>
    public static byte[] Read(string name) {
        using Stream file = typeof(SplashPicture).Assembly.GetManifestResourceStream(name)
            ?? throw new InvalidOperationException($"The host holds no {name}.");
        byte[] bytes = new byte[file.Length];
        file.ReadExactly(bytes);
        return bytes;
    }
}
