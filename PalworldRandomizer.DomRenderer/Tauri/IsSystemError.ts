/** The number of an error of the system, with which Rust ends the text of each one, in any language of the system. */
const _systemError = /\(os error (\d+)\)/;

/** Whether the error of a function of Tauri tells one of the numbers that the system gives its errors. */
export function IsSystemError(error: unknown, numbers: readonly number[]): boolean {
    return numbers.includes(Number(_systemError.exec(String(error))?.[1]));
}