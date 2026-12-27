/**
 * Why the app cannot open a chosen file: nothing is at its place, the path leads to a folder, the system does not let
 * the app read the file, the browser waits for the permission of the user to read a file that it kept, or the file has
 * changed and the browser reads it only after a new choice.
 */
export type GameFileObstacle = "Missing" | "Folder" | "Unopened" | "NeedsPermission" | "Changed";