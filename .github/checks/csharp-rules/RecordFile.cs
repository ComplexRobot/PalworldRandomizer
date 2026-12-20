using System.Text.Json;

/// <summary>
/// The output file, which holds each record that the rules comments and names hand over as one line of JSON.
/// </summary>
internal sealed class RecordFile(string path) : IRecordWriter {
    /// <summary>
    /// The end of each line of the file.
    /// </summary>
    private const string _lineEnd = "\n";

    /// <summary>
    /// Serializes the record as JSON and appends it to the file as one line.
    /// </summary>
    public void Append(object record) => File.AppendAllText(path, JsonSerializer.Serialize(record) + _lineEnd);
}