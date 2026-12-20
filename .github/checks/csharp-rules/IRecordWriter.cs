/// <summary>
/// Writes the records that the rules comments and names hand over to the writing checks.
/// </summary>
internal interface IRecordWriter {
    /// <summary>
    /// Appends the record to the output as one line of JSON.
    /// </summary>
    void Append(object record);
}