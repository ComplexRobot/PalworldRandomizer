using NeoAstra;

// Opens a window of NeoAstra with one line of HTML, writes what the page answers and ends with 0 when it answered.
int answered = 1;
_ = NeoApplication.Run(new() { ApplicationName = "Gate" }, async app => {
    NeoWindow window = app.CreateWindow(new() { Title = "Gate", IsVisible = true });
    Console.WriteLine("Window opened");
    NeoEnvironment environment = await app.CreateEnvironmentAsync();
    NeoAstra.NeoAstra view = await environment.CreateWebViewAsync(NeoAstraHost.FillWindow(window));
    view.ProcessFailed += (_, failure) => {
        Console.WriteLine($"Web process failed: {failure.Kind} {failure.ProcessDescription}");
        app.ForceShutdown(1);
    };
    view.NavigationCompleted += async (_, navigation) => {
        string? sum = await view.EvaluateScriptAsync("document.body.textContent + (20 + 22)");
        Console.WriteLine($"Page loaded: {navigation.IsSuccess}, answer {sum}, {environment.GetType().Name}");
        answered = navigation.IsSuccess && sum?.Contains("42", StringComparison.Ordinal) == true ? 0 : 1;
        app.ForceShutdown(answered);
    };
    await view.LoadHtmlAsync("<body>gate </body>");
});
return answered;
