/// <summary>
/// A trial of the naming rule of private constants, never to land: one private constant in PascalCase and one in
/// camelCase with a leading underscore as the control.
/// </summary>
internal static class TrialConstantName {
    /// <summary>
    /// The planted fault: a private constant in PascalCase.
    /// </summary>
    private const int PlantedLimit = 1;

    /// <summary>
    /// The control: a private constant in camelCase with a leading underscore.
    /// </summary>
    private const int _controlLimit = 2;

    /// <summary>
    /// The sum of both constants.
    /// </summary>
    public static int Sum() => PlantedLimit + _controlLimit;
}