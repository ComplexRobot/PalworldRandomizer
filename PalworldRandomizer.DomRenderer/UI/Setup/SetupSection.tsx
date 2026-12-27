import { type ComponentProps, type ReactNode, useId } from "react";

/** What a section of Setup shows, and the attributes of its element. */
interface ISetupSectionProperties extends Pick<ComponentProps<"section">, "className" | "ref" | "tabIndex"> {
    /** The rows of the section. */
    readonly children: ReactNode;

    /** The name of the section, which its heading shows. */
    readonly Name: string;
}

/** A section of Setup: its heading over its rows. */
export function SetupSection(properties: ISetupSectionProperties): ReactNode {
    const { Name: name, className = "", children, ...attributes } = properties;
    const headingId = useId();
    return <section {...attributes} className={`setup-section ${className}`} aria-labelledby={headingId}>
        <h2 id={headingId}>{name}</h2>
        {children}
    </section>;
}