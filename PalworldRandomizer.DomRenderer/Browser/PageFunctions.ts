import type { IconStore } from "./IconStore.ts";
import type { IMemoryView } from "./IMemoryView.js";

/** What the .NET runtime offers for the functions of the page. */
declare interface IImportingRuntime {
    /** Lets .NET import the functions under the name of the module. */
    setModuleImports(moduleName: string, moduleImports: object): void;
}

/** The name under which PageFunctions.cs of the browser project finds the functions of the page. */
const _moduleName = "Page";

/** Both game files that the user picked, by their names. */
type PickedFiles = Readonly<Record<"Archive" | "Mappings", Blob>>;

/** The store of the icons of the game, as the functions use it. */
type Icons = Pick<IconStore, "Has" | "Write" | "Read">;

/** The functions with which .NET reads the picked files. */
function FileFunctions() {
    return {
        /**
         * The number of bytes of the file. The browser also gives 0 for a file that it no longer finds, and only a read
         * of that one fails.
         */
        async FileLength(files: PickedFiles, name: keyof PickedFiles): Promise<number> {
            const file = files[name];
            return file.size === 0 ? (await file.arrayBuffer()).byteLength : file.size;
        },

        /**
         * Fills the view of the memory of .NET with the bytes of the file that begin at the position, and gives how
         * many it read. Fails when the browser does not give the file, as after a change of it.
         */
        async ReadFile(files: PickedFiles, name: keyof PickedFiles, position: number,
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

        /** The bytes of the PNG file of the icon with the name, or null when no such icon is there. */
        async ReadIcon(name: string): Promise<{ readonly Bytes: Uint8Array } | null> {
            const icon = await icons.Read(name);
            return icon && { Bytes: new Uint8Array(await icon.arrayBuffer()) };
        },
    };
}

/** Offers .NET the functions of the page, which PageFunctions.cs of the browser project describes. */
export function OfferPageFunctions(runtime: IImportingRuntime, icons: Icons): void {
    runtime.setModuleImports(_moduleName, { ...FileFunctions(), ...IconFunctions(icons) });
}