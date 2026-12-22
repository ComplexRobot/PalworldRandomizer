import { Menu } from "@tauri-apps/api/menu/menu";

/** The name of the app in its menu. */
const _appName = "Palworld Randomizer";

/**
 * Gives the app on macOS a menu with the commands that edit text, through which the system sends their keys to the
 * page. It holds no command that takes a key of the app, as the menu of Tauri does with Command+W.
 */
export async function SetEditMenu(): Promise<void> {
    const menu = await Menu.new({
        items: [
            { text: _appName, items: [{ item: "Hide" }, { item: "Quit" }] },
            {
                text: "Edit",
                items: [{ item: "Undo" }, { item: "Redo" }, { item: "Cut" }, { item: "Copy" }, { item: "Paste" },
                    { item: "SelectAll" }],
            },
        ],
    });
    await menu.setAsAppMenu();
}