using System.Globalization;
using Avalonia.Data.Converters;
using Avalonia.Media.Imaging;
using Avalonia.Platform;

namespace PalworldRandomizer.Views;

/// <summary>
/// Turns the code of a country into the picture of its flag in <c>Resources/Flags</c>, among the resources of the
/// assembly that holds this class.
/// </summary>
public sealed class FlagConverter : IValueConverter {
    /// <summary>
    /// The address of the folder that holds the flag pictures.
    /// </summary>
    private static readonly string Folder =
        $"avares://{typeof(FlagConverter).Assembly.GetName().Name}/Resources/Flags/";

    /// <summary>
    /// The ending of the name of each flag picture.
    /// </summary>
    private const string Ending = ".png";

    /// <summary>
    /// The address of the flag picture of <paramref name="countryCode"/>.
    /// </summary>
    public static Uri Address(string countryCode) => new(Folder + countryCode + Ending);

    /// <summary>
    /// The flag picture of the country code <paramref name="value"/>.
    /// </summary>
    public object? Convert(object? value, Type targetType, object? parameter, CultureInfo culture) =>
        new Bitmap(AssetLoader.Open(Address((string)value!)));

    /// <summary>
    /// Throws, because a picture does not turn back into a country code.
    /// </summary>
    public object? ConvertBack(object? value, Type targetType, object? parameter, CultureInfo culture) =>
        throw new NotSupportedException();
}