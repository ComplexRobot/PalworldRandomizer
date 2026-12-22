import { Menu } from "@tauri-apps/api/menu/menu";

/** An entry of a menu as Tauri takes it: a command of the system, or a menu of its own with a text and its entries. */
declare interface IMenuEntry {
    /** The command of the system. */
    readonly item?: string;

    /** The text of the menu. */
    readonly text?: string;

    /** The entries of the menu. */
    readonly items?: readonly IMenuEntry[];
}

/** The menus of the app: its own and the one that edits text. */
const _menus: readonly IMenuEntry[] = [
    { text: "Palworld Randomizer", items: [{ item: "Hide" }, { item: "Quit" }] },
    {
        text: "Edit",
        items: [{ item: "Undo" }, { item: "Redo" }, { item: "Cut" }, { item: "Copy" }, { item: "Paste" },
            { item: "SelectAll" }],
    },
];

/**
 * Gives the app on macOS a menu with the commands that edit text, through which the system sends their keys to the
 * page. It holds no command that takes a key of the app, as the menu of Tauri does with Command+W.
 */
export async function SetEditMenu(): Promise<void> {
    const menu = await Menu.new({ items: [..._menus] });
    await menu.setAsAppMenu();
}