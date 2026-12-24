import { Component, type ReactNode } from "react";
import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { ErrorLog } from "../Host/ErrorLog.js";
import { TextOf, type Texts } from "../Texts/Texts.ts";

/** What a drawing guard draws, and what it shows and does after an error. */
interface IDrawingGuardProperties {
    /** What the guard draws. */
    readonly children: ReactNode;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The name of the text that tells the user how to go on after an error. */
    readonly AdviceName: "FailedPageText" | "FailedWindowText";

    /** The log that gets the error. */
    readonly ErrorLog: ErrorLog;
}

/** The state of a drawing guard. */
interface IDrawingGuardState {
    /** Whether React met an error while it drew the children. */
    readonly HasFailed: boolean;
}

/**
 * Draws its children. After an error in one of them it logs the error and shows in their place that something went
 * wrong and how to go on, and the rest of the UI stays. It is a class, because React tells only those of such an error.
 */
export class DrawingGuard extends Component<IDrawingGuardProperties, IDrawingGuardState> {
    /** The state of the guard, which React follows. */
    public override state: IDrawingGuardState = { HasFailed: false };

    /** Logs the error of a child, which React has removed with the others, and shows the message. */
    public override componentDidCatch(error: unknown): void {
        this.props.ErrorLog.ReportError(ErrorText(error));
        this.setState({ HasFailed: true });
    }

    /** The children, or the message after an error. */
    public override render(): ReactNode {
        const { children, Texts: texts, AdviceName: adviceName } = this.props;

        if (!this.state.HasFailed) {
            return children;
        }

        return <div className="drawing-failure" role="alert">
            <h2>{TextOf(texts, "UnhandledErrorTitle")}</h2>
            <p>{TextOf(texts, adviceName)}</p>
        </div>;
    }
}