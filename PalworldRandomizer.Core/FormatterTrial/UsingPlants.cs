using Newtonsoft.Json;
using System.Globalization;

namespace PalworldRandomizer.Core.FormatterTrial;

using System.Text;

/// <summary>Holds the using directive plants of the formatter trial.</summary>
internal static class UsingPlants {
    /// <summary>Returns the number as JSON text, built with a string builder.</summary>
    internal static string Describe(int number) {
        var builder = new StringBuilder();
        builder.Append(JsonConvert.SerializeObject(number.ToString(CultureInfo.InvariantCulture)));
        return builder.ToString();
    }
}