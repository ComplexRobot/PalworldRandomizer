using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shell;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The window's resize border, laid over its content: a band along each side and a square at each corner, each
/// <see cref="SystemParameters.WindowResizeBorderThickness"/> thick, where Windows resizes the window in that
/// direction. It keeps the border working where content that takes input in the title area covers it.
/// </summary>
internal sealed class ResizeEdges : Grid {
    /// <summary>
    /// The direction, the place and the parts of the border's thickness of each band and square: whether its width and
    /// its height are the border's thickness, or stretch otherwise. The corners come last, over the bands.
    /// </summary>
    private static readonly IReadOnlyList<Edge> Edges = [
        new(ResizeGripDirection.Left, HorizontalAlignment.Left, VerticalAlignment.Stretch),
        new(ResizeGripDirection.Top, HorizontalAlignment.Stretch, VerticalAlignment.Top),
        new(ResizeGripDirection.Right, HorizontalAlignment.Right, VerticalAlignment.Stretch),
        new(ResizeGripDirection.Bottom, HorizontalAlignment.Stretch, VerticalAlignment.Bottom),
        new(ResizeGripDirection.TopLeft, HorizontalAlignment.Left, VerticalAlignment.Top),
        new(ResizeGripDirection.TopRight, HorizontalAlignment.Right, VerticalAlignment.Top),
        new(ResizeGripDirection.BottomRight, HorizontalAlignment.Right, VerticalAlignment.Bottom),
        new(ResizeGripDirection.BottomLeft, HorizontalAlignment.Left, VerticalAlignment.Bottom),
    ];

    /// <summary>
    /// Puts a transparent band or square for each of <see cref="Edges"/> into the grid.
    /// </summary>
    public ResizeEdges() {
        Thickness thickness = SystemParameters.WindowResizeBorderThickness;
        Edges.Select(edge => Grip(edge, thickness)).ToList().ForEach(grip => Children.Add(grip));
    }

    /// <summary>
    /// The band or square of <paramref name="edge"/>, <paramref name="thickness"/> thick across the side it lies on.
    /// </summary>
    private static Border Grip(Edge edge, Thickness thickness) {
        Border grip = new() {
            Background = Brushes.Transparent,
            HorizontalAlignment = edge.Horizontal,
            VerticalAlignment = edge.Vertical,
        };

        if (edge.Horizontal != HorizontalAlignment.Stretch) {
            grip.Width = edge.Horizontal == HorizontalAlignment.Left ? thickness.Left : thickness.Right;
        }

        if (edge.Vertical != VerticalAlignment.Stretch) {
            grip.Height = edge.Vertical == VerticalAlignment.Top ? thickness.Top : thickness.Bottom;
        }

        WindowChrome.SetResizeGripDirection(grip, edge.Direction);
        return grip;
    }

    /// <summary>
    /// One band or square of the border: the direction it resizes in and where it lies in the window.
    /// </summary>
    /// <param name="Direction">The direction the window resizes in from it.</param>
    /// <param name="Horizontal">Its place from left to right; it is as wide as the border unless it stretches.</param>
    /// <param name="Vertical">Its place from top to bottom; it is as high as the border unless it stretches.</param>
    private sealed record Edge(ResizeGripDirection Direction, HorizontalAlignment Horizontal,
        VerticalAlignment Vertical);
}