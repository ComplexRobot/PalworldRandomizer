/** An event of the user's input that reached the page. */
interface IHeardEvent {
    /** The type of the event, such as mousedown. */
    readonly Type: string;

    /** The distance of the pointer from the left side in the pixels of the page, or -1 for a key. */
    readonly Left: number;

    /** The distance from the top. */
    readonly Top: number;

    /** The key, or an empty text. */
    readonly Key: string;

    /** The start of the element that got the event. */
    readonly Target: string;
}

/** A point of the page, in its pixels. */
interface IPagePoint {
    /** The distance from the left side. */
    readonly Left: number;

    /** The distance from the top. */
    readonly Top: number;
}

/** What the scripts of the driver find in the page, in a script world that the app cannot see. */
export interface IPageProbe {
    /** The input that the page heard since the last call of ForgetHeard. */
    readonly Heard: readonly IHeardEvent[];

    /** Where the pointer was at the last move that the page heard, or null before the first. */
    readonly Pointer: IPagePoint | null;

    /** Empties the list Heard, so that it then tells only of the input that follows. */
    ForgetHeard(): void;

    /**
     * Looks again after each change of the page and each input until the test gives a value, for at most as many
     * milliseconds as the limit. Gives a text in JSON with the value, or with what the page shows then.
     */
    Until(test: () => unknown, limit: number): Promise<string>;

    /** What the content policy of the page blocked, each as its directive and the address. */
    readonly Blocked: readonly string[];

    /** Whether the page has the keys and has neither lost nor got them within the last moment. */
    readonly KeepsKeys: boolean;

    /** The elements of the selector that show. */
    All(selector: string): readonly HTMLElement[];

    /** The first element of the selector that shows and has the name. */
    Named(selector: string, name: string): HTMLElement | undefined;

    /** The box or list with the label that shows. */
    Labeled(label: string): HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement | undefined;

    /**
     * Scrolls the element into view, and gives its middle once a click there reaches it: the element rests, nothing
     * covers it, and the page did not change for two frames. Null until then.
     */
    SpotOf(element: Element): IPagePoint | null;

    /** Each tab with a star at the selected one, then the word in the search box of each page from the left. */
    Pages(): string;

    /** The distance of the first tab from the left side of the page, in the pixels of the page. */
    FirstTabLeft(): number;

    /** The title and the text of each toast. */
    Toasts(): readonly string[];

    /** What Setup says of the game files. */
    FilesStatus(): string;

    /** The path in the box of each game file. */
    FileBoxes(): readonly string[];
}