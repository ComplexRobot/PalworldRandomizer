namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// The looks of the elements. Each UI holds the colors, fonts and sizes of each look. Some looks also say what the
/// element is to assistive technology.
/// </summary>
public enum ElementRole {
    /// <summary>
    /// The standard look of the element's kind: text on one line, a symbol at the size of the text, a button with a
    /// frame and a container with a small space between its children.
    /// </summary>
    Plain,

    /// <summary>
    /// The app icon before the first tab, at the size of a symbol.
    /// </summary>
    AppIcon,

    /// <summary>
    /// The flag of a language, 21 wide and 15 high.
    /// </summary>
    Flag,

    /// <summary>
    /// A symbol smaller than the text, such as the chevron of a button that opens a list.
    /// </summary>
    SmallSymbol,

    /// <summary>
    /// A symbol about twice the size of the text, such as the symbol of a large button.
    /// </summary>
    LargeSymbol,

    /// <summary>
    /// A symbol in a slot of fixed width that keeps its width while the symbol is not shown, such as the check mark of
    /// a row in a list.
    /// </summary>
    Mark,

    /// <summary>
    /// A button without a frame or background of its own until the pointer is over it.
    /// </summary>
    FlatButton,

    /// <summary>
    /// A flat button with little padding, such as the close button of a tab.
    /// </summary>
    SmallFlatButton,

    /// <summary>
    /// A button over the whole width of its container, with generous padding and its content at the left.
    /// </summary>
    LargeButton,

    /// <summary>
    /// The symbol and the title of a tab in the tab strip, which assistive technology takes as the tab. The close
    /// button lies beside it, since a tab hides the controls inside it from assistive technology.
    /// </summary>
    Tab,

    /// <summary>
    /// The content of an entry of the tab strip that acts as a button, an Undo item or the plus, which assistive
    /// technology takes as a button.
    /// </summary>
    StripButton,

    /// <summary>
    /// The row of the window's own buttons, which a UI whose system gives the window none puts over a corner of the
    /// window.
    /// </summary>
    WindowButtons,

    /// <summary>
    /// A button of the window itself, which takes no keyboard focus, as the window buttons of the systems do not.
    /// </summary>
    WindowButton,

    /// <summary>
    /// A row of buttons with little space between them.
    /// </summary>
    Toolbar,

    /// <summary>
    /// The bar under the tab strip, with padding and a line along its bottom.
    /// </summary>
    TitleRow,

    /// <summary>
    /// Small text on a rounded background, such as the version of the build.
    /// </summary>
    Badge,

    /// <summary>
    /// Small text in a dimmed color.
    /// </summary>
    Caption,

    /// <summary>
    /// Text that wraps onto as many lines as it needs.
    /// </summary>
    Paragraph,

    /// <summary>
    /// Text in a heavier weight.
    /// </summary>
    Strong,

    /// <summary>
    /// Text larger than the standard and in a heavier weight.
    /// </summary>
    Heading,

    /// <summary>
    /// Wrapping text in a dimmed color, such as the line of description under a heading.
    /// </summary>
    Description,

    /// <summary>
    /// Large wrapping text with a wide margin, as the title of a page.
    /// </summary>
    PageTitle,

    /// <summary>
    /// A column of limited width in the middle of its space, with a wide margin and wide space between its children.
    /// </summary>
    PageColumn,

    /// <summary>
    /// The bar along the bottom of the window.
    /// </summary>
    StatusBar,

    /// <summary>
    /// The column of the toasts at the top right of the space under it.
    /// </summary>
    ToastStack,

    /// <summary>
    /// One toast: a box of fixed width with a background, a border and rounded corners.
    /// </summary>
    Toast,
}