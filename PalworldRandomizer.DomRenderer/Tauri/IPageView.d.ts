/** The view of the page in the window, whose splash the host shows until the page takes its place. */
export interface IPageView {
    /** Puts the page beside the splash, where it draws without covering it. */
    StepAside(): Promise<void>;

    /** Puts the page over the splash and the whole window. */
    Cover(): Promise<void>;

    /** Keeps the page over the whole window when the size of the window changes, and gives the page the keys. */
    Attach(): Promise<void>;
}