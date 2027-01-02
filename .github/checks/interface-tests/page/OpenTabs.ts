import { Numbers } from "./Numbers.ts";
import type { TestApp } from "./TestApp.ts";

/** Opens as many further tabs as the count says, each by a press of the shortcut. */
export async function OpenTabs(app: TestApp, count: number): Promise<void> {
    await app.Press(Numbers(count).map(() => "Control+KeyT").join(" "));
}