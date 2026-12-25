import { Menu } from "@tauri-apps/api/menu/menu";
import { TextOf, type Texts } from "../UI/Texts/Texts.ts";

/** An entry of a menu as Tauri takes it: a command of the system, or a menu of its own with a text and its entries. */
declare interface IMenuEntry {
    /** The command of the system. */
    readonly item?: string;

    /** The text of the menu. */
    readonly text?: string;

    /** The entries of the menu. */
    readonly items?: readonly IMenuEntry[];
}

/** The commands in the menus of the app, its own and the one that edits text, by the name of the menu's text. */
const _menus: Readonly<Record<string, readonly string[]>> = {
    WindowTitle: ["Hide", "Quit"],
    EditMenuName: ["Undo", "Redo", "Cut", "Copy", "Paste", "SelectAll"],
};

/**
 * Gives the app on macOS a menu with the commands that edit text, through which the system sends their keys to the
 * page. It holds no command that takes a key of the app, as the menu of Tauri does with Command+W.
 */
export async function SetEditMenu(texts: Texts): Promise<void> {
    const menus = Object.entries(_menus).map(([name, commands]): IMenuEntry => (
        { text: TextOf(texts, name), items: commands.map((item): IMenuEntry => ({ item })) }));
    const menu = await Menu.new({ items: menus });
    await menu.setAsAppMenu();
}