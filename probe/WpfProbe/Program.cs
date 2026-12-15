using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shell;
using ProbeTree;

namespace WpfProbe;

public static class Program
{
    [STAThread]
    public static void Main()
    {
#pragma warning disable WPF0001
        var app = new Application { ThemeMode = ThemeMode.Dark };
#pragma warning restore WPF0001
        var fonts = new Uri(Path.Combine(AppContext.BaseDirectory, "Fonts") + Path.DirectorySeparatorChar);
        var renderer = new Renderer(new FontFamily(fonts, "./#FluentSystemIcons-Regular"));
        var titleArea = renderer.Render(Sample.TitleArea);
        DockPanel.SetDock(titleArea, Dock.Top);
        var root = new DockPanel { Children = { titleArea, renderer.Render(Sample.Page) } };
        var window = new Window
        {
            Title = Sample.Title,
            Width = 640,
            Height = 360,
            FontFamily = new FontFamily(fonts, "./#Inter Variable"),
            Content = root,
        };
        WindowChrome.SetWindowChrome(window, new WindowChrome
        {
            CaptionHeight = 36,
            GlassFrameThickness = new Thickness(0, 36, 0, 0),
            UseAeroCaptionButtons = true,
        });

        // Test-only: tells the start script where to hover, to picture the hover state.
        window.ContentRendered += (_, _) => TestHook.WritePoint(renderer.HoverTarget);
        app.Run(window);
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
            "canvas" => Fill(new Canvas { Height = 36 }, node),
            _ => throw new NotSupportedException(node.Kind),
        };
        if (node.Text == "Settings")
        {
            HoverTarget = element;
            ToolTipService.SetInitialShowDelay(element, 0);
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
            WindowChrome.SetIsHitTestVisibleInChrome(element, true);
            panel.Children.Add(element);
        }

        return panel;
    }
}

public static class TestHook
{
    public static void WritePoint(FrameworkElement? target)
    {
        var folder = Environment.GetEnvironmentVariable("RUNNER_TEMP");
        if (target is null || folder is null)
        {
            return;
        }

        var point = target.PointToScreen(new Point(target.ActualWidth / 2, target.ActualHeight / 2));
        File.WriteAllText(Path.Combine(folder, "hover-point.txt"), $"{(int)point.X} {(int)point.Y}");
    }
}
