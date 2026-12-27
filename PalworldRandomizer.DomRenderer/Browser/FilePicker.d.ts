/** Opens the dialog whose files the browser can remember. Fails with an AbortError when it gives no file. */
export declare type FilePicker = (options: {
    /** The kinds of files that the dialog offers beside all files. It shows those of the first kind at first. */
    readonly types: readonly {
        /** The name of the kind, which the dialog shows. */
        readonly description: string;

        /** The endings of the files, by the type of their contents. */
        readonly accept: Readonly<Record<string, readonly string[]>>;
    }[];
}) => Promise<readonly FileSystemFileHandle[]>;

declare global {
    /** What the window has in Chromium beyond the standard. */
    interface Window {
        /** Opens the dialog whose files the browser can remember. */
        readonly showOpenFilePicker?: FilePicker;
    }

    /** What the handle of a file has in Chromium beyond the standard. */
    interface FileSystemHandle {
        /** Whether the page may read the file, without a question to the user. */
        queryPermission?(): Promise<PermissionState>;

        /** Asks the user whether the page may read the file, which works only during a click. */
        requestPermission?(): Promise<PermissionState>;
    }

    /** What a dropped item has in Chromium beyond the standard. */
    interface DataTransferItem {
        /** The handle of a dropped file or folder, which the page has to ask for during the event of the drop. */
        getAsFileSystemHandle?(): Promise<FileSystemFileHandle | FileSystemDirectoryHandle | null>;
    }
}