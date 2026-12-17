namespace PalworldRandomizer.Core.NamingTrial;

/// <summary>
/// An interface named without the leading I, beside a control named with it.
/// </summary>
public static class InterfaceTrial {
    /// <summary>
    /// The interface named without the leading I.
    /// </summary>
    public interface NamedWithoutI {
        /// <summary>
        /// A number.
        /// </summary>
        int Number { get; }
    }

    /// <summary>
    /// The control, named with the leading I.
    /// </summary>
    public interface INamedWithI {
        /// <summary>
        /// A number.
        /// </summary>
        int Number { get; }
    }
}