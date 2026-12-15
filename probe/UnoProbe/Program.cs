using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using ProbeTree;
using Uno.UI.Hosting;

namespace UnoProbe;

public static class Program
{
    [STAThread]
    public static void Main() => UnoPlatformHostBuilder.Create().App(() => new App()).UseX11().UseWin32().Build().Run();
}

public sealed class App : Application
{
    public App()
    {
        RequestedTheme = ApplicationTheme.Dark;
        Uno.UI.FeatureConfiguration.Font.DefaultTextFontFamily = "ms-appx:///Assets/Fonts/InterVariable.ttf#Inter Variable";
    }

    protected override void OnLaunched(LaunchActivatedEventArgs args)
    {
        Resources.MergedDictionaries.Add(new XamlControlsResources());
        var renderer = new Renderer(new FontFamily("ms-appx:///Assets/Fonts/FluentSystemIcons-Regular.ttf#FluentSystemIcons-Regular"));
        var titleArea = renderer.Render(Sample.TitleArea);
        var page = renderer.Render(Sample.Page);
        Grid.SetRow(page, 1);
        var root = new Grid
        {
            RowDefinitions = { new RowDefinition { Height = GridLength.Auto }, new RowDefinition() },
            Children = { titleArea, page },
            Background = new SolidColorBrush(Microsoft.UI.ColorHelper.FromArgb(255, 32, 32, 32)),
        };
        var window = new Window { Title = Sample.Title, Content = root };
        if (Microsoft.UI.Windowing.AppWindowTitleBar.IsCustomizationSupported())
        {
            window.AppWindow.TitleBar.ExtendsContentIntoTitleBar = true;
            window.SetTitleBar(titleArea);
        }

        // Test-only: tells the start script where to hover, to picture the hover state.
        root.Loaded += (_, _) => TestHook.PrintPoint(renderer.HoverTarget, window);
        window.Activate();
    }
}

public sealed class Renderer(FontFamily symbols)
{
    public FrameworkElement? HoverTarget { get; private set; }

    public FrameworkElement Render(Node node)
    {
        FrameworkElement element = node.Kind switch
        {
            "text" => new TextBlock { Text = node.Text, Margin = new Thickness(8) },
            "tab" or "button" => new Button { Content = Label(node), Margin = new Thickness(8, 4, 8, 4) },
            "textbox" => new TextBox { Text = node.Text, MaxWidth = 240, Margin = new Thickness(8) },
            "column" => Fill(new StackPanel { HorizontalAlignment = HorizontalAlignment.Left }, node),
            "canvas" => Fill(new Canvas { Height = 44 }, node),
            _ => throw new NotSupportedException(node.Kind),
        };
        if (node.Text == "Settings")
        {
            HoverTarget = element;
            ToolTipService.SetToolTip(element, node.Text);
        }

        return element;
    }

    private StackPanel Label(Node node)
    {
        var label = new StackPanel { Orientation = Orientation.Horizontal };
        if (node.Symbol is not null)
        {
            label.Children.Add(new TextBlock { Text = node.Symbol, FontFamily = symbols, FontSize = 16 });
        }

        if (node.Text is not null)
        {
            label.Children.Add(new TextBlock { Text = node.Text, Margin = new Thickness(6, 0, 0, 0) });
        }

        return label;
    }

    private Panel Fill(Panel panel, Node node)
    {
        foreach (var child in node.Children ?? Array.Empty<Node>())
        {
            var element = Render(child);
            Canvas.SetLeft(element, child.X);
            Canvas.SetTop(element, child.Y);
            panel.Children.Add(element);
        }

        return panel;
    }
}

public static class TestHook
{
    public static void PrintPoint(FrameworkElement? target, Window window)
    {
        if (target is null)
        {
            return;
        }

        var point = target.TransformToVisual(null)
            .TransformPoint(new Windows.Foundation.Point(target.ActualWidth / 2, target.ActualHeight / 2));
        Console.WriteLine($"HOVER-POINT {(int)point.X} {(int)point.Y}");
        var folder = Environment.GetEnvironmentVariable("RUNNER_TEMP");
        if (OperatingSystem.IsWindows() && folder is not null)
        {
            var origin = window.AppWindow.Position;
            File.WriteAllText(Path.Combine(folder, "hover-point.txt"), $"{origin.X + (int)point.X} {origin.Y + (int)point.Y}");
        }
    }
}
