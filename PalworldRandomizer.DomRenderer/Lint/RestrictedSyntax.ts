/** A piece of syntax that no-restricted-syntax of ESLint fails, as its options take it. */
declare interface IRestriction {
    /** The selector of the nodes that fail. */
    readonly selector: string;

    /** The message at each of them. */
    readonly message: string;
}

/** The message of a restricted way to insert markup. */
const _markupMessage = "Insert data as text or control values, not as HTML.";

/** The selector of a block without a statement, whether or not it holds a comment. */
const _emptyBlock = "BlockStatement:not(:has(> :not(EmptyStatement)))";

/** The message at a catch that drops its error. */
const _catchMessage = "A catch must hold a statement that handles the error or throws it again.";

/** The syntax that fails in every file. */
export const RestrictedEverywhere: readonly IRestriction[] = [
    { selector: "TSEnumDeclaration", message: "Use a union of literal types for a fixed set of choices." },
    {
        selector: "AssignmentExpression > MemberExpression.left[property.name=/^(innerHTML|outerHTML)$/]",
        message: _markupMessage,
    },
    {
        selector: "CallExpression[callee.property.name="
            + "/^(insertAdjacentHTML|setHTMLUnsafe|createContextualFragment)$/]",
        message: _markupMessage,
    },
    {
        selector: "CallExpression[callee.object.name='document'][callee.property.name=/^(write|writeln)$/]",
        message: _markupMessage,
    },
    { selector: "JSXAttribute[name.name='dangerouslySetInnerHTML']", message: _markupMessage },
    { selector: `CatchClause > ${_emptyBlock}`, message: _catchMessage },
    { selector: `CallExpression[callee.property.name='catch'] > :function > ${_emptyBlock}`, message: _catchMessage },
];

/** The selector of a comparison by size or a calculation, which is each binary operator but those that only match. */
const _calculation = "BinaryExpression[operator!=/^(?:[!=]==?|in|instanceof)$/]";

/** The selector of a statement or expression that takes one of two ways by its test. */
const _choice = ":matches(IfStatement, ConditionalExpression)";

/** The selector of an expression that joins conditions with && or ||, whose first one may decide what is drawn. */
const _joinedConditions = "LogicalExpression[operator!='??']";

/** The selectors of the calculations in a condition, on its own or at any depth. */
const _calculatedConditions: readonly string[] = [
    `${_choice} > ${_calculation}.test`, `${_choice} > *.test ${_calculation}`,
    `${_joinedConditions} > ${_calculation}`, `${_joinedConditions} > *.left ${_calculation}`,
];

/** The syntax that fails in drawing code beside that which fails in every file. */
export const RestrictedInDrawing: readonly IRestriction[] = [{
    selector: `:matches(${_calculatedConditions.join(", ")})`,
    message: "Drawing code holds no rules or calculations. Decide this in a module without drawing code, and test only "
        + "its result here.",
}];