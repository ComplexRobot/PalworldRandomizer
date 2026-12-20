namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Review trial of #307: IDE0020, IDE0038, IDE0016 and IDE0070 planted from their documented examples.
/// Never lands.
/// </summary>
public sealed class AnalyzerGapTrial {
    /// <summary>
    /// The text that the throw plants store.
    /// </summary>
    private string _text = "";

    /// <summary>
    /// IDE0020: an is check, then the cast saved in a local, as documented.
    /// </summary>
    public static int IsCastSaved(object o) {
        if (o is int) {
            var i = (int)o;
            return i + 1;
        }

        return 0;
    }

    /// <summary>
    /// IDE0020 with a type that is not built in, so var is right.
    /// </summary>
    public static int IsCastSavedUri(object source) {
        if (source is Uri) {
            var uri = (Uri)source;
            return uri.Port;
        }

        return 0;
    }

    /// <summary>
    /// IDE0038: an is check, then the cast used inline, as documented.
    /// </summary>
    public static int IsCastInline(object o) {
        if (o is int) {
            if ((int)o == 1) {
                return 1;
            }
        }

        return 0;
    }

    /// <summary>
    /// IDE0016: a null check and throw, then the assignment, as documented.
    /// </summary>
    public void Store(string text) {
        if (text == null) {
            throw new ArgumentNullException(nameof(text));
        }

        _text = text;
    }

    /// <summary>
    /// The length of the stored text.
    /// </summary>
    public int Length() => _text.Length;

    /// <summary>
    /// A base class whose hash code is zero, as documented.
    /// </summary>
    public class HashBase {
        /// <inheritdoc/>
        public override int GetHashCode() => 0;
    }

    /// <summary>
    /// IDE0070: a hash code combined by hand from the base and a field, as documented.
    /// </summary>
    public sealed class HashDerived : HashBase {
        /// <summary>
        /// The hashed value.
        /// </summary>
        private readonly int _j = 1;

        /// <inheritdoc/>
        public override int GetHashCode() {
            var hashCode = 339610899;
            hashCode = hashCode * -1521134295 + base.GetHashCode();
            hashCode = hashCode * -1521134295 + _j.GetHashCode();
            return hashCode;
        }
    }
}