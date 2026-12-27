/// <summary>
/// The code that .NET runs before the app's program when the variable DOTNET_STARTUP_HOOKS names this assembly. It
/// stands for a library that writes to the console: it writes the name of CUE4Parse there once the program loads that.
/// </summary>
internal static class StartupHook {
    /// <summary>The library whose loading the hook tells.</summary>
    public const string Library = "CUE4Parse";

    /// <summary>
    /// Has the console get the name of the library.
    /// </summary>
    public static void Initialize() => AppDomain.CurrentDomain.AssemblyLoad += (domain, loading) => {
        if (loading.LoadedAssembly.GetName().Name == Library) {
            Console.WriteLine(Library);
        }
    };
}