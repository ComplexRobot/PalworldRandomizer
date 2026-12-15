using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The tab strip of the GTK app. It shows a <see cref="StripEntryWidget"/> for each entry of the
/// <see cref="ITabStrip"/>, hands the strip their sizes and its own width, puts each entry at the place the strip
/// gives, and reports to the strip what the pointer does over it. GTK has no call that captures the pointer, so the
/// strip does nothing on <see cref="ITabStrip.DragStarted"/>: GTK sends the moves and the release of a pressed button
/// to the widget that took the press until the button is released.
/// </summary>
internal sealed class StripPanel {
    /// <summary>
    /// The CSS class of the strip, which the style sheet's strip section styles.
    /// </summary>
    private const string CssClass = "tab-strip";

    /// <summary>
    /// The CSS class of the entry of the selected tab.
    /// </summary>
    private const string SelectedCssClass = "selected";

    /// <summary>
    /// GTK's button number that makes a click gesture take every button.
    /// </summary>
    private const uint AllButtons = 0;

    /// <summary>
    /// The count of presses that GTK gives the second press of a double-click.
    /// </summary>
    private const int DoubleClickPresses = 2;

    /// <summary>
    /// The width GTK reports for a widget it has not given a size yet.
    /// </summary>
    private const int UnallocatedWidth = 0;

    /// <summary>
    /// GTK's value for no size request, and for a size that is not given when a widget is measured.
    /// </summary>
    private const int NoSize = -1;

    /// <summary>
    /// The width the strip reports for the room for the window buttons and for the content beside the entries, since
    /// the header bar keeps GTK's window buttons, the app icon and the controls at the right end outside the strip.
    /// </summary>
    private const double NoWidth = 0;

    /// <summary>
    /// The pointer buttons that the strip reports, by GTK's number of each.
    /// </summary>
    private static readonly IReadOnlyDictionary<uint, PointerButton> Buttons = new Dictionary<uint, PointerButton> {
        [Gdk.Constants.BUTTON_PRIMARY] = PointerButton.Left,
        [Gdk.Constants.BUTTON_MIDDLE] = PointerButton.Middle,
        [Gdk.Constants.BUTTON_SECONDARY] = PointerButton.Right,
    };

    /// <summary>
    /// The strip model whose entries the panel shows.
    /// </summary>
    private readonly ITabStrip strip;

    /// <summary>
    /// The characters of the entries' symbols.
    /// </summary>
    private readonly ISymbolCharacters symbols;

    /// <summary>
    /// The interface texts of the entries.
    /// </summary>
    private readonly ILocalizedTexts texts;

    /// <summary>
    /// The area under the entries, which takes the strip's width and the height of all rows, and tells when GTK gives
    /// it another size.
    /// </summary>
    private readonly Gtk.DrawingArea area = Gtk.DrawingArea.New();

    /// <summary>
    /// The panel over <see cref="area"/> that holds the entries at their places.
    /// </summary>
    private readonly Gtk.Fixed entriesPanel = Gtk.Fixed.New();

    /// <summary>
    /// The gesture that takes the presses and releases of every pointer button in the strip.
    /// </summary>
    private readonly Gtk.GestureClick click = Gtk.GestureClick.New();

    /// <summary>
    /// The controller that takes the pointer's moves in the strip.
    /// </summary>
    private readonly Gtk.EventControllerMotion motion = Gtk.EventControllerMotion.New();

    /// <summary>
    /// The widget of each entry that the panel shows.
    /// </summary>
    private readonly Dictionary<StripEntry, StripEntryWidget> shown = [];

    /// <summary>
    /// The entries, in their order, whose sizes the panel handed the strip last.
    /// </summary>
    private IReadOnlyList<StripEntry> measured = [];

    /// <summary>
    /// Builds the panel of <paramref name="strip"/>, with the entries' symbols from <paramref name="symbols"/> and
    /// their texts from <paramref name="texts"/>, and follows the strip from now on.
    /// </summary>
    public StripPanel(ITabStrip strip, ISymbolCharacters symbols, ILocalizedTexts texts) {
        this.strip = strip;
        this.symbols = symbols;
        this.texts = texts;
        Widget.AddCssClass(CssClass);
        Widget.SetHexpand(true);
        Widget.SetChild(area);
        Widget.AddOverlay(entriesPanel);
        click.SetButton(AllButtons);
        click.OnPressed += (_, pressed) => Press(pressed.NPress, pressed.X, pressed.Y);
        click.OnReleased += (_, released) => Release(released.X, released.Y);
        click.OnCancel += (_, _) => strip.LoseCapture();
        motion.OnMotion += (_, moved) => Move(moved.X, moved.Y);
        Widget.AddController(click);
        Widget.AddController(motion);
        area.OnResize += (_, _) => Measure();
        strip.Changed += (_, _) => Show();
        strip.WindowSwitchRequested += (_, _) => SwitchWindow();
        Show();
    }

    /// <summary>
    /// The widget of the strip, which the header bar holds.
    /// </summary>
    public Gtk.Overlay Widget { get; } = Gtk.Overlay.New();

    /// <summary>
    /// Makes a widget for each new entry and drops the widget of each entry that is gone. Then hands the strip the
    /// sizes again when the entries differ from those it measured last, and puts the entries at their places.
    /// </summary>
    private void Show() {
        shown.Keys.Except(strip.Entries).ToList().ForEach(Remove);
        strip.Entries.Except(shown.Keys).ToList().ForEach(Add);

        if (strip.Entries.SequenceEqual(measured)) {
            Place();
        } else {
            Measure();
        }
    }

    /// <summary>
    /// Makes the widget of <paramref name="entry"/> and adds it to the panel, which measures the entries again when
    /// the widget's content changes.
    /// </summary>
    private void Add(StripEntry entry) {
        var entryWidget = new StripEntryWidget(entry, strip, symbols, texts);
        entryWidget.ContentChanged += (_, _) => Measure();
        shown[entry] = entryWidget;
        entriesPanel.Put(entryWidget.Widget, 0, 0);
    }

    /// <summary>
    /// Takes the widget of <paramref name="entry"/> out of the panel, after it stops following its entry.
    /// </summary>
    private void Remove(StripEntry entry) {
        shown[entry].Dispose();
        entriesPanel.Remove(shown[entry].Widget);
        shown.Remove(entry);
    }

    /// <summary>
    /// Hands the strip the size each entry needs and the width GTK gave the strip, then puts the entries at their
    /// places. Does nothing until GTK has given the strip a width.
    /// </summary>
    private void Measure() {
        int width = area.GetWidth();

        if (width == UnallocatedWidth) {
            return;
        }

        measured = [.. strip.Entries];
        strip.Measure(new(
            width,
            [.. measured.Select(entry => SizeOf(shown[entry].Widget))],
            WindowButtonsLeft: NoWidth,
            WindowButtonsRight: NoWidth,
            LeadingWidth: NoWidth,
            TrailingWidth: NoWidth));
        Place();
    }

    /// <summary>
    /// The size <paramref name="widget"/> needs, without the size it was given at its last place.
    /// </summary>
    private static EntrySize SizeOf(Gtk.Widget widget) {
        widget.SetSizeRequest(NoSize, NoSize);
        widget.Measure(Gtk.Orientation.Horizontal, NoSize, out _, out int width, out _, out _);
        widget.Measure(Gtk.Orientation.Vertical, width, out _, out int height, out _, out _);
        return new(width, height);
    }

    /// <summary>
    /// Puts each entry at its place, marks the entry of the selected tab, and gives the strip the height of all rows.
    /// </summary>
    private void Place() {
        strip.Places.ToList().ForEach(Put);
        shown.Values.ToList().ForEach(static entryWidget => entryWidget.Widget.RemoveCssClass(SelectedCssClass));
        shown.Values.Where(entryWidget => entryWidget.Entry.Tab == strip.SelectedTab).ToList()
            .ForEach(static entryWidget => entryWidget.Widget.AddCssClass(SelectedCssClass));
        area.SetContentHeight((int)Math.Ceiling(strip.Height));
    }

    /// <summary>
    /// Puts the widget of the entry of <paramref name="place"/> at that place, at its size.
    /// </summary>
    private void Put(EntryPlace place) {
        Gtk.Box widget = shown[place.Entry].Widget;
        widget.SetSizeRequest((int)place.Width, (int)place.Height);
        entriesPanel.Move(widget, place.Left, place.Top);
    }

    /// <summary>
    /// Reports a press of a pointer button at the strip's point <paramref name="left"/>, <paramref name="top"/>, and a
    /// double-click when it is the second press of the left button. The press is claimed for the strip, so that the
    /// header bar under it neither moves nor maximizes the window nor opens its menu.
    /// </summary>
    private void Press(int pressCount, double left, double top) {
        click.SetState(Gtk.EventSequenceState.Claimed);

        if (!Buttons.TryGetValue(click.GetCurrentButton(), out PointerButton button)) {
            return;
        }

        StripEntry? entry = EntryAt(left, top);
        strip.Press(button, new(left, top), entry);

        if (button == PointerButton.Left && pressCount == DoubleClickPresses) {
            strip.DoubleClick(entry == null);
        }
    }

    /// <summary>
    /// Reports the release of a pointer button at the strip's point <paramref name="left"/>, <paramref name="top"/>,
    /// and a middle click when the middle button is released over an entry.
    /// </summary>
    private void Release(double left, double top) {
        StripEntry? entry = EntryAt(left, top);
        strip.Release(new(left, top), entry);

        if (entry != null && click.GetCurrentButton() == Gdk.Constants.BUTTON_MIDDLE) {
            strip.MiddleClick(entry);
        }
    }

    /// <summary>
    /// Reports a move of the pointer to the strip's point <paramref name="left"/>, <paramref name="top"/>, with
    /// whether the left button is down.
    /// </summary>
    private void Move(double left, double top) => strip.Move(
        new(left, top),
        EntryAt(left, top),
        motion.GetCurrentEventState().HasFlag(Gdk.ModifierType.Button1Mask));

    /// <summary>
    /// The entry whose widget GTK finds at the strip's point <paramref name="left"/>, <paramref name="top"/>, or null
    /// when there is none.
    /// </summary>
    private StripEntry? EntryAt(double left, double top) => EntryOf(Widget.Pick(left, top, Gtk.PickFlags.Default));

    /// <summary>
    /// The entry whose widget is <paramref name="widget"/> or holds it, or null when the widget lies in no entry.
    /// </summary>
    private StripEntry? EntryOf(Gtk.Widget? widget) => widget == null || widget == Widget
        ? null
        : shown.Values.FirstOrDefault(entryWidget => entryWidget.Widget == widget)?.Entry
            ?? EntryOf(widget.GetParent());

    /// <summary>
    /// Switches the strip's window between maximized and normal.
    /// </summary>
    private void SwitchWindow() {
        if (Widget.GetRoot() is Gtk.Window window) {
            window.Maximized = !window.Maximized;
        }
    }
}