namespace CSharpTests;

/// <summary>
/// One entry of the table of date formats in <c>.github/checks/FileNameDates.json</c>.
/// </summary>
/// <param name="Format">The date format.</param>
/// <param name="Time">The date and time.</param>
/// <param name="Name">What the format makes of the date and time.</param>
public sealed record FileNameExample(string Format, DateTime Time, string Name);