import { JsonValue } from "./JsonValue.ts";
import { ReadText } from "./LicenseFiles.ts";

/** The JSON text of the file at the path. */
export async function ReadJson(path: string): Promise<JsonValue> {
    return JsonValue.Parse(path, await ReadText(path));
}