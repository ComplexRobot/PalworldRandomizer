import { screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";

/** Clicks the right mouse button on the history button of the name, which opens its list. */
export async function RightClick(name: string): Promise<void> {
    await userEvent.pointer({ keys: "[MouseRight]", target: screen.getByRole("button", { name }) });
}

/** The rows of the open list, or none while no list is open. */
export function OpenRows(): readonly HTMLElement[] {
    return screen.queryAllByRole("menu").flatMap(list => within(list).getAllByRole("menuitem"));
}

/** The titles of the rows of the open list. */
export function OpenTitles(): readonly (string | null)[] {
    return OpenRows().map(row => row.textContent);
}