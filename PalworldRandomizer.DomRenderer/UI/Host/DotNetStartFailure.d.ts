/**
 * Why .NET did not start in the page: the browser could not download a file of .NET, it refused the memory that .NET
 * needs, or something else went wrong.
 */
export type DotNetStartFailure = "NotLoaded" | "NoMemory" | "NotStarted";