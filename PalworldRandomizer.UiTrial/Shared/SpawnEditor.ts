import { autocompletion, completionKeymap, type Completion, type CompletionContext, type CompletionResult }
    from "@codemirror/autocomplete";
import { defaultKeymap, history, historyKeymap } from "@codemirror/commands";
import { yaml } from "@codemirror/lang-yaml";
import { codeFolding, defaultHighlightStyle, foldGutter, foldKeymap, HighlightStyle, syntaxHighlighting }
    from "@codemirror/language";
import { lintGutter, linter, type Diagnostic } from "@codemirror/lint";
import { EditorState, type Range } from "@codemirror/state";
import { Decoration, EditorView, highlightActiveLine, keymap, lineNumbers, ViewPlugin, WidgetType,
    type DecorationSet, type ViewUpdate } from "@codemirror/view";
import { tags } from "@lezer/highlight";
import { pals, PictureOf, type IPal } from "./Pals.ts";

/** The symbol after a key named Key. */
const _symbol = /(?<=\bKey: )\w+/gu;

/** The value after a key named OnlyTime. */
const _time = /(?<=\bOnlyTime: )\S+/gu;

/** The values that OnlyTime takes. */
const _times = ["Night", "Day", "None"];

/** The text that the editor opens with: groups with Pals, and in the second group a time that does not exist. */
export function SampleText(): string {
    const groups = Array.from({ length: 40 }, (_, index) => {
        const pal = pals[index % pals.length]?.symbol ?? "";
        return `  - Weight: ${String(10 + index)}
    OnlyTime: ${index === 1 ? "Nigth" : _times[index % 3] ?? ""}
    PalList:
      - PalId:
          Key: ${pal}
        Level: ${String(12 + index)}
        Level_Max: ${String(15 + index)}
        Num: 1
        Num_Max: 2`;
    });
    return `# In-memory spawn table\nSpawnGroupList:\n${groups.join("\n")}\n`;
}

/** The picture and the name of a Pal in place of its symbol. */
class PalWidget extends WidgetType {
    /** The Pal. */
    private readonly _pal: IPal;

    /** Shows the Pal. */
    public constructor(pal: IPal) {
        super();
        this._pal = pal;
    }

    /** Whether the other widget shows the same Pal. */
    public override eq(other: PalWidget): boolean {
        return other._pal === this._pal;
    }

    /** Makes the element. */
    public override toDOM(): HTMLElement {
        const chip = document.createElement("span");
        const picture = document.createElement("img");
        chip.className = "pal-chip";
        chip.title = this._pal.symbol;
        picture.src = PictureOf(this._pal);
        picture.alt = "";
        chip.append(picture, this._pal.name);
        return chip;
    }
}

/** The widgets for the symbols on the screen that the selection does not touch. */
function PalWidgets(view: EditorView): DecorationSet {
    const widgets = view.visibleRanges.flatMap(({ from, to }) =>
        Array.from(view.state.sliceDoc(from, to).matchAll(_symbol)).flatMap((match): Range<Decoration>[] => {
            const start = from + match.index;
            const end = start + match[0].length;
            const pal = pals.find(known => known.symbol === match[0]);
            const edited = view.state.selection.ranges.some(range => range.from <= end && range.to >= start);
            return pal === undefined || edited ? [] : [Decoration.replace({ widget: new PalWidget(pal) }).range(start,
                end)];
        }));
    return Decoration.set(widgets, true);
}

/** Draws the widgets again when the text, the selection or the part on the screen changes. */
const _palNames = ViewPlugin.define(view => ({
    decorations: PalWidgets(view),
    update(update: ViewUpdate): void {
        if (update.docChanged || update.selectionSet || update.viewportChanged) {
            this.decorations = PalWidgets(update.view);
        }
    },
}), { decorations: plugin => plugin.decorations });

/** One mark for each value of OnlyTime that does not exist. */
function WrongTimes(view: EditorView): Diagnostic[] {
    return Array.from(view.state.doc.toString().matchAll(_time)).filter(match => !_times.includes(match[0]))
        .map(match => ({
            from: match.index,
            to: match.index + match[0].length,
            severity: "error",
            message: `OnlyTime takes ${_times.join(", ")}, not ${match[0]}.`,
        }));
}

/** The Pals for the symbol at the caret, found by symbol or by name. */
function CompletePal(context: CompletionContext): CompletionResult | null {
    const word = context.matchBefore(/(?<=\bKey: )\w*/u);

    if (word === null) {
        return null;
    }

    const wanted = word.text.toLowerCase();
    const options = pals.filter(pal => `${pal.symbol} ${pal.name}`.toLowerCase().includes(wanted))
        .map((pal): Completion => ({ label: pal.symbol, displayLabel: pal.name, detail: pal.symbol }));
    return { from: word.from, options, filter: false };
}

/** Draws the picture of the Pal in a row of the list of completions. */
function CompletionPicture(completion: Completion): Node | null {
    const pal = pals.find(known => known.symbol === completion.label);

    if (pal === undefined) {
        return null;
    }

    const picture = document.createElement("img");
    picture.src = PictureOf(pal);
    picture.alt = "";
    return picture;
}

/** The colors of the parts of the text. */
const _colors = HighlightStyle.define([
    { tag: tags.comment, color: "#7f93a3", fontStyle: "italic" },
    { tag: [tags.propertyName, tags.definition(tags.propertyName)], color: "#8fc3e8" },
    { tag: [tags.content, tags.string], color: "#e8c98f" },
]);

/** Opens the editor with the text in the element. */
export function OpenEditor(parent: HTMLElement): EditorView {
    return new EditorView({
        parent,
        state: EditorState.create({
            doc: SampleText(),
            extensions: [
                lineNumbers(),
                codeFolding(),
                foldGutter({ openText: "\u2212", closedText: "+" }),
                lintGutter(),
                history(),
                yaml(),
                syntaxHighlighting(_colors),
                syntaxHighlighting(defaultHighlightStyle, { fallback: true }),
                highlightActiveLine(),
                linter(WrongTimes, { delay: 100 }),
                autocompletion({ override: [CompletePal],
                    addToOptions: [{ render: CompletionPicture, position: 20 }], icons: false }),
                _palNames,
                keymap.of([...completionKeymap, ...foldKeymap, ...historyKeymap, ...defaultKeymap]),
                EditorView.contentAttributes.of({ "aria-label": "Spawn table", "data-control": "editor" }),
                EditorView.theme({}, { dark: true }),
            ],
        }),
    });
}
