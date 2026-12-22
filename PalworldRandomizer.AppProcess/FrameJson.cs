using System.Text.Json.Serialization;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The JSON form of a <see cref="Frame"/>, with the kind by its name, generated at build time.
/// </summary>
[JsonSourceGenerationOptions(UseStringEnumConverter = true, RespectRequiredConstructorParameters = true,
    RespectNullableAnnotations = true)]
[JsonSerializable(typeof(Frame))]
internal sealed partial class FrameJson : JsonSerializerContext;