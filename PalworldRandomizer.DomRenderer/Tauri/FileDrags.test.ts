import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import type { PhysicalPosition } from "@tauri-apps/api/dpi";
import type * as jsdom from "jsdom";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import { RunOn } from "../RendererTests/RunOn.ts";
import type { FileDrag } from "../UI/Host/FileDrag.js";
import { FileDrags } from "./FileDrags.ts";

/** What takes each message of the web view about a drag. */
type DropListener = Parameters<ConstructorParameters<typeof FileDrags>[0]["onDragDropEvent"]>[0];

/** The systems of the desktop app. */
type SystemName = Parameters<typeof RunOn>[1];

/** The scale of the page in the tests. */
const _pageScale = 1.5;

/** The path of a file. */
const _path = "/games/Pal-Windows.pak";

/** The address of a link. */
const _link = "https://example.com/";

/** The place of the pointer that the web view tells at each step. */
const _toldPlace: Readonly<Pick<PhysicalPosition, "x" | "y">> = { x: 300, y: 150 };

/** The page of a system, over which the user drags. */
class DraggedPage {
    /** The steps that the listener got. */
    private readonly _steps: object[] = [];

    /** Whether the listener takes a drop at the place of each step. */
    private _takesDrops = true;

    /** The window, whose document gets the moves on Linux. */
    private readonly _window: jsdom.DOMWindow = NewWindow();

    /** What takes the messages of the web view. */
    private _listener: DropListener | null = null;

    /** Lets the page run on the system until the test ends, on a screen with the scale. */
    public constructor(context: TestContext, system: SystemName, screenScale = 1) {
        RunOn(context, system);
        Object.defineProperty(globalThis, "document", { value: this._window.document, configurable: true });
        Object.defineProperty(globalThis, "devicePixelRatio", { value: screenScale * _pageScale, configurable: true });
        const drags = new FileDrags({
            /** Keeps the listener. */
            onDragDropEvent: listener => {
                this._listener = listener;
                return Promise.resolve(() => undefined);
            },
        }, () => _pageScale, Assert.ifError);
        drags.Watch(drag => this.Note(drag));
    }

    /** The steps that the listener got, in their order. A dropped file is its path. */
    public get Steps(): readonly object[] {
        return this._steps;
    }

    /** Lets the listener take no drop from now on. */
    public RefuseDrops(): void {
        this._takesDrops = false;
    }

    /** Begins a drag of the paths over the page. */
    public Enter(...paths: readonly string[]): void {
        this._listener?.({ payload: { type: "enter", paths, position: _toldPlace } });
    }

    /** Has the web view tell a move of the pointer. */
    public Move(): void {
        this._listener?.({ payload: { type: "over", position: _toldPlace } });
    }

    /** Drops the paths. */
    public Drop(...paths: readonly string[]): void {
        this._listener?.({ payload: { type: "drop", paths, position: _toldPlace } });
    }

    /** Ends the drag without a drop. */
    public Leave(): void {
        this._listener?.({ payload: { type: "leave" } });
    }

    /** Has the page itself get a move of the pointer, and returns the effect that the page gives a drop there. */
    public MoveInPage(clientX: number, clientY: number): string {
        const move = new this._window.MouseEvent("dragover", { clientX, clientY, bubbles: true, cancelable: true });
        const data: Pick<DataTransfer, "dropEffect"> = { dropEffect: "none" };
        Object.defineProperty(move, "dataTransfer", { value: data });
        this._window.document.body.dispatchEvent(move);
        return move.defaultPrevented ? data.dropEffect : "refused";
    }

    /** Adds the step to the list. */
    private Note(drag: FileDrag): boolean {
        this._steps.push(drag.Kind === "Dropped" ? { ...drag, Files: drag.Files.map(file => file.Text) } : drag);
        return this._takesDrops;
    }
}

/** Tests that the place of a drag is the one told, divided by the scale, at each step on the system. */
async function TestPlace(system: SystemName, screenScale: number, scale: number): Promise<void> {
    await test(`a drag of a file on ${system} tells its place in the pixels of the page`, context => {
        const page = new DraggedPage(context, system, screenScale);
        const place = { Left: _toldPlace.x / scale, Top: _toldPlace.y / scale };
        page.Enter(_path);
        page.Move();
        page.Drop(_path);
        Assert.deepEqual(page.Steps, [{ Kind: "Over", Place: place }, { Kind: "Over", Place: place },
            { Kind: "Dropped", Place: place, Files: [_path] }]);
    });
}

await TestPlace("Windows", 1.25, 1.875);
await TestPlace("Mac", 2, 1.5);

await test("on Linux, a drag is where the page gets it, and the page takes a drop where the listener does", context => {
    const page = new DraggedPage(context, "Linux");
    page.Enter(_path);
    Assert.equal(page.MoveInPage(40, 30), "copy");
    page.RefuseDrops();
    Assert.equal(page.MoveInPage(50, 60), "refused");
    page.Move();
    page.Drop(_path);
    Assert.deepEqual(page.Steps, [{ Kind: "Over", Place: { Left: 40, Top: 30 } },
        { Kind: "Over", Place: { Left: 50, Top: 60 } },
        { Kind: "Dropped", Place: { Left: 50, Top: 60 }, Files: [_path] }]);
});

await test("a drag that leaves the window tells so and is over", context => {
    const page = new DraggedPage(context, "Linux");
    page.Enter(_path);
    page.Leave();
    Assert.equal(page.MoveInPage(40, 30), "refused");
    Assert.deepEqual(page.Steps, [{ Kind: "Left" }]);
});

await test("a drag without a file tells nothing, and one of a link and a file tells only the file", context => {
    const page = new DraggedPage(context, "Linux");
    page.Enter(_link);
    Assert.equal(page.MoveInPage(40, 30), "refused");
    page.Drop(_link);
    Assert.deepEqual(page.Steps, []);
    page.Enter(_link, _path);
    page.Drop(_link, _path);
    Assert.deepEqual(page.Steps, [{ Kind: "Dropped", Place: { Left: 40, Top: 30 }, Files: [_path] }]);
});