using System.Collections.ObjectModel;
using System.Collections.Specialized;
using System.ComponentModel;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.Threading;
using Avalonia.VisualTree;
using Dock.Avalonia.Controls;
using Dock.Model.Core;
using Dock.Model.Mvvm.Controls;
using PalworldRandomizer.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// The tab strip of an <see cref="IShellViewModel"/>. Dock's document tab strip shows the shell's entries as documents
/// of a document dock that the strip keeps in step with the shell, and the strip's code turns the user's acts on them
/// into calls of the shell.
/// </summary>
public partial class TabStripView : UserControl {
    /// <summary>
    /// The height of one row of the strip, which the desktop window's title bar matches.
    /// </summary>
    public const double RowHeight = 36;

    /// <summary>
    /// Defines the <see cref="LeadingContent"/> property.
    /// </summary>
    public static readonly StyledProperty<object?> LeadingContentProperty =
        AvaloniaProperty.Register<TabStripView, object?>(nameof(LeadingContent));

    /// <summary>
    /// Defines the <see cref="TrailingContent"/> property.
    /// </summary>
    public static readonly StyledProperty<object?> TrailingContentProperty =
        AvaloniaProperty.Register<TabStripView, object?>(nameof(TrailingContent));

    /// <summary>
    /// How far the pointer must move with the left button down before a press on a tab becomes a drag.
    /// </summary>
    private const double DragThreshold = 4;

    /// <summary>
    /// The documents that the strip shows, in the shell's order and with the plus last.
    /// </summary>
    private readonly ObservableCollection<IDockable> shown = [];

    /// <summary>
    /// The document of each of the shell's entries.
    /// </summary>
    private readonly Dictionary<object, TabStripEntry> documents = [];

    /// <summary>
    /// The shell whose entries the strip shows.
    /// </summary>
    private IShellViewModel? shell;

    /// <summary>
    /// The document dock that holds the shown documents.
    /// </summary>
    private DocumentDock? dock;

    /// <summary>
    /// The document of the plus.
    /// </summary>
    private TabStripEntry? plus;

    /// <summary>
    /// True while the strip shows the shell's state, so that a change of the selection then is no act of the user.
    /// </summary>
    private bool showingShell;

    /// <summary>
    /// The tab that the left button went down on, until the button goes up.
    /// </summary>
    private ITabViewModel? pressedTab;

    /// <summary>
    /// Where the left button went down on <see cref="pressedTab"/>.
    /// </summary>
    private Point pressPoint;

    /// <summary>
    /// True once the pointer has moved far enough for the press to be a drag.
    /// </summary>
    private bool dragging;

    /// <summary>
    /// Loads the markup in <c>TabStripView.axaml</c> and listens to the user's acts on the strip.
    /// </summary>
    public TabStripView() {
        InitializeComponent();
        Strip.AddHandler(PointerPressedEvent, OnStripPressed, RoutingStrategies.Tunnel);
        Strip.AddHandler(PointerMovedEvent, OnStripMoved, RoutingStrategies.Tunnel);
        Strip.AddHandler(PointerReleasedEvent, OnStripReleased, RoutingStrategies.Tunnel);
        Strip.SelectionChanged += OnSelectionChanged;
        AddHandler(DoubleTappedEvent, OnDoubleTapped);
    }

    /// <summary>
    /// The content before the first tab, in the first row.
    /// </summary>
    public object? LeadingContent {
        get => GetValue(LeadingContentProperty);
        set => SetValue(LeadingContentProperty, value);
    }

    /// <summary>
    /// The content at the right end of the first row.
    /// </summary>
    public object? TrailingContent {
        get => GetValue(TrailingContentProperty);
        set => SetValue(TrailingContentProperty, value);
    }

    /// <summary>
    /// Follows the shell that becomes the data context.
    /// </summary>
    protected override void OnDataContextChanged(EventArgs change) {
        base.OnDataContextChanged(change);

        if (shell == null && DataContext is IShellViewModel newShell) {
            Follow(newShell);
        }
    }

    /// <summary>
    /// Builds the document dock for <paramref name="newShell"/> and keeps it in step with the shell's entries and
    /// selected tab from now on.
    /// </summary>
    private void Follow(IShellViewModel newShell) {
        shell = newShell;
        dock = new() { Factory = new TabStripFactory(newShell), VisibleDockables = shown, CanCreateDocument = false };
        plus = Document(new PlusEntry());
        ((INotifyCollectionChanged)newShell.Entries).CollectionChanged += (_, _) => ShowShell();
        newShell.PropertyChanged += OnShellChanged;
        Strip.DataContext = dock;
        Strip.ItemsSource = shown;
        ShowShell();
    }

    /// <summary>
    /// Shows the selected tab when the shell selects another.
    /// </summary>
    private void OnShellChanged(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(IShellViewModel.SelectedTab)) {
            ShowShell();
        }
    }

    /// <summary>
    /// Puts the documents of the shell's entries and the plus in the shell's order, keeping the documents that stay,
    /// and selects the document of the selected tab.
    /// </summary>
    private void ShowShell() {
        showingShell = true;
        documents.Keys.Except(shell!.Entries).ToList().ForEach(entry => documents.Remove(entry));
        List<IDockable> wanted = [.. shell.Entries.Select(DocumentOf), plus!];
        shown.Except(wanted).ToList().ForEach(document => shown.Remove(document));
        wanted.Select((document, index) => (Document: document, Index: index)).ToList()
            .ForEach(place => Place(place.Document, place.Index));
        Strip.SelectedItem = documents.GetValueOrDefault(shell.SelectedTab);
        showingShell = false;
    }

    /// <summary>
    /// The document of <paramref name="entry"/>, made the first time the entry is shown.
    /// </summary>
    private TabStripEntry DocumentOf(object entry) =>
        documents.TryGetValue(entry, out TabStripEntry? known) ? known : documents[entry] = Document(entry);

    /// <summary>
    /// A new document of the dock that stands for <paramref name="entry"/>. Only a tab's document can close, and no
    /// document floats, pins or takes part in Dock's own drag.
    /// </summary>
    private TabStripEntry Document(object entry) => new() {
        Entry = entry,
        Owner = dock,
        Factory = dock!.Factory,
        CanClose = entry is ITabViewModel,
        CanFloat = false,
        CanPin = false,
        CanDrag = false,
        CanDrop = false,
    };

    /// <summary>
    /// Puts <paramref name="document"/> at <paramref name="index"/> of the shown documents, by moving it there when it
    /// is shown already.
    /// </summary>
    private void Place(IDockable document, int index) {
        int current = shown.IndexOf(document);

        if (current < 0) {
            shown.Insert(index, document);
        } else if (current != index) {
            shown.Move(current, index);
        }
    }

    /// <summary>
    /// Hands the user's choice of a document to the shell once the strip's handling of the press is over: a tab gets
    /// selected, an Undo item brings its tab back, and the plus adds a tab.
    /// </summary>
    private void OnSelectionChanged(object? sender, SelectionChangedEventArgs selection) {
        if (!showingShell && Strip.SelectedItem is TabStripEntry { Entry: var chosen }) {
            Dispatcher.UIThread.Post(() => Choose(chosen));
        }
    }

    /// <summary>
    /// Selects the tab <paramref name="chosen"/>, brings back the tab of the Undo item <paramref name="chosen"/>, or
    /// adds a tab for the plus.
    /// </summary>
    private void Choose(object chosen) {
        switch (chosen) {
            case ITabViewModel tab:
                shell!.SelectedTab = tab;
                break;
            case IClosedTabViewModel closedTab:
                shell!.RestoreTabCommand.Execute(closedTab);
                break;
            default:
                shell!.NewTabCommand.Execute(null);
                break;
        }
    }

    /// <summary>
    /// Notes a press of the left button on a tab, outside its close button, as the possible start of a drag.
    /// </summary>
    private void OnStripPressed(object? sender, PointerPressedEventArgs pressed) {
        dragging = false;
        pressPoint = pressed.GetPosition(Strip);
        pressedTab = pressed.GetCurrentPoint(Strip).Properties.IsLeftButtonPressed && pressed.Source is Visual source
            ? TabAt(source)
            : null;
    }

    /// <summary>
    /// The tab whose entry holds <paramref name="source"/>, or null when it is no tab or the source is in a button.
    /// </summary>
    private static ITabViewModel? TabAt(Visual source) => source.GetSelfAndVisualAncestors().OfType<Button>().Any()
        ? null
        : (source.FindAncestorOfType<DocumentTabStripItem>(true)?.DataContext as TabStripEntry)?.Entry as ITabViewModel;

    /// <summary>
    /// Turns the press into a drag once the pointer has moved far enough, and then moves the dragged tab to where the
    /// pointer is.
    /// </summary>
    private void OnStripMoved(object? sender, PointerEventArgs moved) {
        Point point = moved.GetPosition(Strip);

        if (pressedTab != null && !dragging && Distance(point, pressPoint) >= DragThreshold) {
            dragging = true;
            moved.Pointer.Capture(Strip);
        }

        if (dragging) {
            DragTo(point);
        }
    }

    /// <summary>
    /// Ends a drag.
    /// </summary>
    private void OnStripReleased(object? sender, PointerReleasedEventArgs released) {
        pressedTab = null;
        dragging = false;
    }

    /// <summary>
    /// Moves the dragged tab before or after the entry under <paramref name="point"/>, by the half of the entry the
    /// point is in, or to the last place when the point is on the plus.
    /// </summary>
    private void DragTo(Point point) {
        Control? target = Strip.GetRealizedContainers()
            .FirstOrDefault(container => BoundsOf(container).Contains(point));

        if (target?.DataContext is not TabStripEntry { Entry: var entry } || entry == pressedTab) {
            return;
        }

        int dragged = shell!.Entries.IndexOf(pressedTab!);
        int slot = entry is PlusEntry
            ? shell.Entries.Count
            : shell.Entries.IndexOf(entry) + (point.X < BoundsOf(target).Center.X ? 0 : 1);
        int index = slot > dragged ? slot - 1 : slot;

        if (index != dragged) {
            shell.MoveTab(pressedTab!, index);
        }
    }

    /// <summary>
    /// The bounds of <paramref name="container"/> in the strip's coordinates.
    /// </summary>
    private Rect BoundsOf(Control container) =>
        new(container.TranslatePoint(default, Strip) ?? default, container.Bounds.Size);

    /// <summary>
    /// The larger of the horizontal and the vertical distance between <paramref name="first"/> and
    /// <paramref name="second"/>.
    /// </summary>
    private static double Distance(Point first, Point second) =>
        Math.Max(Math.Abs(first.X - second.X), Math.Abs(first.Y - second.Y));

    /// <summary>
    /// Toggles the desktop window between maximized and restored on a double-click on empty strip space. In the
    /// browser there is no window, and nothing happens.
    /// </summary>
    private void OnDoubleTapped(object? sender, TappedEventArgs tapped) {
        if (tapped.Source is Visual source && IsEmptySpace(source) && TopLevel.GetTopLevel(this) is Window window) {
            window.WindowState = window.WindowState == WindowState.Maximized
                ? WindowState.Normal
                : WindowState.Maximized;
            tapped.Handled = true;
        }
    }

    /// <summary>
    /// Whether <paramref name="source"/> is empty strip space: in no entry, no button and neither the content before
    /// the first tab nor the content at the right end.
    /// </summary>
    private bool IsEmptySpace(Visual source) => !source.GetSelfAndVisualAncestors().Any(visual =>
        visual is DocumentTabStripItem or Button || visual == LeadingPresenter || visual == TrailingPresenter);
}