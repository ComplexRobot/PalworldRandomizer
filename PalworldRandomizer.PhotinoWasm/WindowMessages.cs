using System.Text.Json;
using System.Text.Json.Serialization;
using Photino.NET;

namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// Reads each message of the page and does what it asks of the window, or writes what it reports to the output. Writes
/// a message it cannot read to the error output and leaves the window as it was.
/// </summary>
internal sealed class WindowMessages {
    /// <summary>
    /// How the messages are written: the property names of <see cref="WindowMessage"/> and the kinds by name.
    /// </summary>
    private readonly JsonSerializerOptions _options = new() {
        Converters = { new JsonStringEnumConverter<WindowMessageKind>(allowIntegerValues: false) },
        RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true,
    };

    /// <summary>
    /// Reads <paramref name="text"/>, a message of the page, and does what it asks of <paramref name="window"/>.
    /// </summary>
    public void Apply(PhotinoWindow window, string text) {
        WindowMessage? message;

        try {
            message = JsonSerializer.Deserialize<WindowMessage>(text, _options);
        } catch (JsonException error) {
            Console.Error.WriteLine($"The page sent a message that is not a window message: {text}: {error.Message}");
            return;
        }

        if (message is null || !IsComplete(message)) {
            Console.Error.WriteLine($"The page sent a window message without the values its kind needs: {text}");
            return;
        }

        Obey(window, message);
    }

    /// <summary>
    /// Whether <paramref name="message"/> holds the values that its kind needs.
    /// </summary>
    private static bool IsComplete(WindowMessage message) => message.Kind switch {
        WindowMessageKind.Move => message.Right is not null && message.Down is not null,
        WindowMessageKind.Error or WindowMessageKind.Key => message.Text is not null,
        _ => true,
    };

    /// <summary>
    /// Does what <paramref name="message"/>, a complete message, asks of <paramref name="window"/>.
    /// </summary>
    private static void Obey(PhotinoWindow window, WindowMessage message) {
        switch (message.Kind) {
            case WindowMessageKind.Minimize:
                window.SetMinimized(true);
                break;
            case WindowMessageKind.Maximize:
                window.SetMaximized(!window.Maximized);
                break;
            case WindowMessageKind.Close:
                window.Close();
                break;
            case WindowMessageKind.Move:
                window.Offset((int)Math.Round(message.Right ?? 0), (int)Math.Round(message.Down ?? 0));
                break;
            case WindowMessageKind.Error:
                Console.Error.WriteLine($"Uncaught error in the page: {message.Text}");
                break;
            case WindowMessageKind.Drawn:
                Console.WriteLine("The renderer drew its first update.");
                break;
            case WindowMessageKind.Key:
                Console.WriteLine($"The page got {message.Text}.");
                break;
            default:
                throw new ArgumentOutOfRangeException(nameof(message), message.Kind, null);
        }
    }
}