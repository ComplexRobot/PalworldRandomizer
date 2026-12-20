import type { Operation, OperationKind } from "../Wire/UpdateOperations.ts";
import type { IDrawing } from "./IDrawing.ts";

/** The operation of the kind. */
type OperationOf<Kind extends OperationKind> = Extract<Operation, { readonly Kind: Kind }>;

/** Applies an operation of the kind to the drawing. */
type OperationApplier<Kind extends OperationKind> = (operation: OperationOf<Kind>, drawing: IDrawing) => void;

/** The applier of each kind of operation. */
export type OperationAppliers = { readonly [Kind in OperationKind]: OperationApplier<Kind> };

/** Applies the operation, whose kind is the given one, to the drawing with the applier of its kind. */
export function ApplyOperation<Kind extends OperationKind>(appliers: OperationAppliers, kind: Kind,
    operation: OperationOf<Kind>, drawing: IDrawing): void {
    appliers[kind](operation, drawing);
}