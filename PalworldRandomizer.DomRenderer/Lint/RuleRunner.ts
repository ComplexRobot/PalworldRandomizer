import type { Rule } from "eslint";

/** Whether to pass on a report of a rule that another rule runs. */
type ReportFilter = (descriptor: Rule.ReportDescriptor) => boolean;

/** Whether the value is a rule that ESLint can run. */
function IsRule(value: unknown): value is Rule.RuleModule {
    return typeof value === "object" && value !== null && "create" in value && typeof value.create === "function";
}

/** The rule of a plugin whose types do not fit those of ESLint, as ESLint types a rule. */
export function RuleOf(value: unknown): Rule.RuleModule {
    if (!IsRule(value)) {
        throw new Error("The plugin gives no rule that ESLint can run.");
    }

    return value;
}

/**
 * Runs the rule of a plugin on the file that the context checks, with the options given instead of those of the
 * configuration, and passes on each of its reports that the filter keeps, all of them by default.
 */
export function RunRule(rule: Rule.RuleModule, context: Rule.RuleContext, options: readonly unknown[],
    keep: ReportFilter = () => true): Rule.RuleListener {
    return rule.create({
        cwd: context.cwd,
        filename: context.filename,
        id: context.id,
        languageOptions: context.languageOptions,
        options: [...options],
        physicalFilename: context.physicalFilename,
        settings: context.settings,
        sourceCode: context.sourceCode,

        /** Passes on the report when the filter keeps it. */
        report(descriptor) {
            if (keep(descriptor)) {
                context.report(descriptor);
            }
        },
    });
}

/** The listener that calls, for each node type, each of the listeners that listen to it, in their order. */
export function MergeListeners(listeners: readonly Rule.RuleListener[]): Rule.RuleListener {
    const nodeTypes = new Set(listeners.flatMap(listener => Object.keys(listener)));
    return Object.fromEntries([...nodeTypes].map(nodeType => [nodeType, (...nodes: readonly unknown[]) => {
        listeners.forEach(listener => {
            const handler = listener[nodeType];

            if (handler !== undefined) {
                Reflect.apply(handler, undefined, nodes);
            }
        });
    }] as const));
}