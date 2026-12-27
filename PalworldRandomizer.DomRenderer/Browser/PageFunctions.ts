import type { GameFileName } from "../UI/Host/GameFileName.js";
import type { IconStore } from "./IconStore.ts";
import type { IImportingRuntime } from "./IImportingRuntime.js";
import type { IMemoryView } from "./IMemoryView.js";

/** The name under which PageFunctions.cs of the browser project finds the functions of the page. */
const _moduleName = "Page";

/** Both game files that the user picked, by their names. */
type PickedFiles = Readonly<Record<GameFileName, Blob>>;

/** The store of the icons of the game, as the functions use it. */
type Icons = Pick<IconStore, "Has" | "Write">;

/** The functions with which .NET reads the picked files. */
function FileFunctions() {
    return {
        /**
         * The number of bytes of the file. The browser also gives 0 for a file that it no longer finds, and only a read
         * of that one fails.
         */
        async FileLength(files: PickedFiles, name: GameFileName): Promise<number> {
            const file = files[name];
            return file.size === 0 ? (await file.arrayBuffer()).byteLength : file.size;
        },

        /**
         * Fills the view of the memory of .NET with the bytes of the file that begin at the position, and gives how
         * many it read. Fails when the browser does not give the file, as after a change of it.
         */
        async ReadFile(files: PickedFiles, name: GameFileName, position: number,
            target: IMemoryView): Promise<number> {
            try {
                const bytes = await files[name].slice(position, position + target.length).arrayBuffer();
                target.set(new Uint8Array(bytes));
                return bytes.byteLength;
            } finally {
                target.dispose();
            }
        },
    };
}

/** The functions with which .NET keeps the icons of the game in the store. */
function IconFunctions(icons: Icons) {
    return {
        /** Whether an icon with the name is there. */
        HasIcon(name: string): Promise<boolean> {
            return icons.Has(name);
        },

        /** Stores the viewed PNG file as the icon with the name. */
        async WriteIcon(name: string, png: IMemoryView): Promise<void> {
            try {
                await icons.Write(name, png.slice());
            } finally {
                png.dispose();
            }
        },
    };
}

/** Offers .NET the functions of the page, which PageFunctions.cs of the browser project describes. */
export function OfferPageFunctions(runtime: IImportingRuntime, icons: Icons): void {
    runtime.setModuleImports(_moduleName, { ...FileFunctions(), ...IconFunctions(icons) });
}