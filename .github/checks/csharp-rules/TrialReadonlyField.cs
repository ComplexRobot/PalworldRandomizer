/// <summary>
/// A trial of the readonly field rule, never to land: one field that nothing assigns after its declaration and one
/// readonly field as the control.
/// </summary>
internal sealed class TrialReadonlyField {
    /// <summary>
    /// The planted fault: a field that nothing assigns after its declaration and that is not readonly.
    /// </summary>
    private int _planted = 1;

    /// <summary>
    /// The control: a readonly field.
    /// </summary>
    private readonly int _control = 2;

    /// <summary>
    /// The sum of both fields.
    /// </summary>
    public int Sum() => _planted + _control;
}