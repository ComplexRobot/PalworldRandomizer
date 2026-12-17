/// <summary>
/// A trial of the brace placement rule, never to land: one method whose opening brace stands on its own line and one
/// whose opening brace ends its declaration line as the control.
/// </summary>
internal static class TrialBraceLine {
    /// <summary>
    /// The planted fault: a method whose opening brace stands on its own line.
    /// </summary>
    public static void Planted()
    {
        Console.WriteLine("planted");
        Console.WriteLine("fault");
    }

    /// <summary>
    /// The control: a method whose opening brace ends its declaration line.
    /// </summary>
    public static void Control() {
        Console.WriteLine("good");
        Console.WriteLine("control");
    }
}