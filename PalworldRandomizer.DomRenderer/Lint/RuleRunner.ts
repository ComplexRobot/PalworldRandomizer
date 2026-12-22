import type { Rule } from "eslint";

/** Whether to pass on a report of a rule that another rule runs. */
type ReportFilter = (descriptor: Rule.ReportDescriptor) => boolean;

/** A listener of a node type, called with the node and nothing else that a rule reads. */
type NodeHandler = (...nodes: readonly unknown[]) => void;

/**
 * Runs the rule of a plugin on the file that the context checks, with the options given instead of those of the
 * configuration, and passes on each of its reports that the filter keeps, all of them by default.
 */
export function RunRule(rule: Rule.RuleModule, context: Rule.RuleContext, options: readonly unknown[],
    keep: ReportFilter = () => true): Rule.RuleListener {
    /** Passes on the report when the filter keeps it. */
    function Report(descriptor: Rule.ReportDescriptor): void {
        if (keep(descriptor)) {
            context.report(descriptor);
        }
    }

    const ruleContext: unknown = Object.create(context, { options: { value: options }, report: { value: Report } });
    return rule.create(ruleContext as Rule.RuleContext);
}

/** The listener that calls, for each node type, each of the listeners that listen to it, in their order. */
export function MergeListeners(listeners: readonly Rule.RuleListener[]): Rule.RuleListener {
    const nodeTypes = new Set(listeners.flatMap(listener => Object.keys(listener)));
    return Object.fromEntries([...nodeTypes].map(nodeType => [nodeType, (...nodes: readonly unknown[]) => {
        listeners.forEach(listener => {
            (listener[nodeType] as NodeHandler | undefined)?.(...nodes);
        });
    }] as const));
}