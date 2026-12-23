import { IsMac, IsWindows } from "../UI/Shared/System.ts";

/** What .NET calls the system for which the app is built. */
interface IDotNetSystem {
    /** The runtime identifier, which names the downloads for the system. */
    readonly RuntimeId: string;

    /**
     * The environment variable that tells the launcher of a .NET program the folder of .NET. The launcher reads the one
     * for its processor before DOTNET_ROOT, which the user may have set.
     */
    readonly FolderVariable: string;
}

/** The names for the system that the app runs on. The app has one build for each system. */
export function DotNetSystem(): IDotNetSystem {
    if (IsMac()) {
        return { RuntimeId: "osx-arm64", FolderVariable: "DOTNET_ROOT_ARM64" };
    }

    return { RuntimeId: IsWindows() ? "win-x64" : "linux-x64", FolderVariable: "DOTNET_ROOT_X64" };
}