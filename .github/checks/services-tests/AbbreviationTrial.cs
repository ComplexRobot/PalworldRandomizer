using System.Text;

namespace ServicesTests;

/// <summary>
/// A trial of the check Abbreviations in names, with names that fail and names that pass.
/// </summary>
internal static class AbbreviationTrial {
    /// <summary>
    /// A host of the trial.
    /// </summary>
    public interface IUIHost {
        /// <summary>
        /// The color of the host.
        /// </summary>
        string UIColor { get; }
    }

    /// <summary>
    /// The name of the trial's character.
    /// </summary>
    public static string NPCID => "NPCName";

    /// <summary>
    /// The number of the trial's item.
    /// </summary>
    public static int ItemID => 1;

    /// <summary>
    /// The size of the trial's stream.
    /// </summary>
    public static int IOStream => 2;

    /// <summary>
    /// The bytes of the text with the number of the items.
    /// </summary>
    public static byte[] SaveCSVFile(
        string rawCSVText,
        int[] itemIDs) => Encoding.UTF8.GetBytes(rawCSVText + itemIDs.Length);

    /// <summary>
    /// Whether the host has a color.
    /// </summary>
    public static bool ShowOKButton(IUIHost host) => host.UIColor.Length > 0;

    /// <summary>
    /// The length of the stream's text.
    /// </summary>
    public static int Measure(string ioStream) => ioStream.Length;

    /// <summary>
    /// The item itself.
    /// </summary>
    public static TUIItem Echo<TUIItem>(TUIItem item) => item;
}