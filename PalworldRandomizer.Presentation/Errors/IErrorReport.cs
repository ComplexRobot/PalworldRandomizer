namespace PalworldRandomizer.Presentation.Errors;

/// <summary>
/// Takes each exception that a UI does not handle.
/// </summary>
public interface IErrorReport {
    /// <summary>
    /// Reports <paramref name="exception"/>, which the UI did not handle.
    /// </summary>
    void Report(Exception exception);
}