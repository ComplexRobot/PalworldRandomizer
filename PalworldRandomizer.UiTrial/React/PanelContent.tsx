import { useEffect, useRef, type ReactNode } from "react";
import type { PanelId } from "../Shared/Panels.ts";
import { OpenEditor } from "../Shared/SpawnEditor.ts";
import { Controls } from "./Controls.tsx";
import { SpawnTree } from "./SpawnTree.tsx";

/** What the panel holds. */
export function PanelContent({ panel }: { readonly panel: PanelId }): ReactNode {
    return <section className="panel" data-panel={panel}>{Content(panel)}</section>;
}

/** The content of the panel. */
function Content(panel: PanelId): ReactNode {
    switch (panel) {
        case "areas": return <SpawnTree />;
        case "editor": return <Editor />;
        case "controls": return <Controls />;
        case "status": return <Status />;
        case "results": return <p className="note">4 templates applied, 6 areas changed.</p>;
    }
}

/** The text editor, which lives as long as the panel. */
function Editor(): ReactNode {
    const parent = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (parent.current === null) {
            return undefined;
        }

        const view = OpenEditor(parent.current);
        return () => {
            view.destroy();
        };
    }, []);

    return <div ref={parent} className="editor" />;
}

/** The progress of the generation. */
function Status(): ReactNode {
    return <div className="note">
        <strong>Generating spawn tables</strong>
        <progress value={46} max={100} aria-label="Generation" />
        <span>Elapsed 00:12, ETA 00:14</span>
    </div>;
}
