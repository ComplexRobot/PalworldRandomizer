using System.Diagnostics.CodeAnalysis;
using static System.String;

namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Review trial plants. See <see cref="Int32.Parse(string)"/> and <see cref="System.String"/> and <see cref="Int64"/>.
/// </summary>
internal static class PredefinedPlants {
    public static Int32 AloneField;
    public static readonly (Int32 Count, String Name) TupleField = (1, "a");
    public static readonly Int32[] ArrayField = [1];
    public static readonly List<Int32> GenericField = [];
    public static readonly Dictionary<String, System.Int64> GenericTwoField = [];
    public static readonly Nullable<Int32> NullableField = null;
    public static readonly System.Collections.Generic.List<Int32> QualifiedGenericField = [];
    public static readonly Type TypeOfField = typeof(Int32);
    public static readonly Object CastField = (Int64)1;
    public static readonly Int16 DefaultField = default(Int16);
    public static readonly string JoinedField = Join(",", "a");
    public static readonly int MaxValueField = Int32.MaxValue;
    public static readonly string EmptyField = String.Empty;
    public static readonly string QualifiedEmptyField = System.String.Empty;
    public static readonly int GlobalField = global::System.Int32.MinValue;
    public static readonly global::System.Int32 GlobalTypeField = 0;
    public static readonly System.IntPtr QualifiedPointerField = 0;
    public static readonly IntPtr AlonePointerField = 0;
    public static readonly UIntPtr AloneUnsignedPointerField = 0;
    public static readonly nint PointerZeroField = IntPtr.Zero;
    public static readonly nint QualifiedPointerZeroField = System.IntPtr.Zero;
    public static readonly nint PointerCastField = (IntPtr)5;
    public static readonly nint QualifiedPointerCastField = (System.IntPtr)5;
    public static readonly Type PointerTypeOfField = typeof(System.UIntPtr);
    public static readonly Type UnsignedTypeOfField = typeof(UIntPtr);
    public static readonly string NameOfField = nameof(Int32);
    public static readonly IEnumerable<string> EmptyListField = Enumerable.Empty<String>();
    public static readonly Func<Int32, string> ShowField = static value => value.ToString();
    public static readonly string MadeField = new String('a', 2);
    public static readonly int[] MadeArrayField = new Int32[2];
    public static readonly int CheckedField = checked((Int32)1L);
    public const int SizeField = sizeof(Int32);

    [System.ComponentModel.DefaultValue(typeof(Int32), "1")]
    public static readonly int AttributeTypeOfField = 1;

    [System.ComponentModel.DefaultValue(Int32.MaxValue)]
    public static readonly int AttributeMemberField = 1;

    [SuppressMessage("Style", "IDE0049", Justification = "Review trial.")]
    public static readonly Int32 AttributeSuppressedField = 1;

    public static Int32 Property { get; } = 1;

    public static bool IsText(Object value) => value is String || value as String != null;

    public static bool Same(object first, object second) => Object.ReferenceEquals(first, second);

    public static T Pick<T>(T value, Int32 count = 0) where T : IComparable<Int32> => count > 0 ? value : value;

    public static int Pragma() {
#pragma warning disable IDE0049
        Int32 value = 1;
#pragma warning restore IDE0049
        return value;
    }

    public static int Loop() {
        int total = 0;

        foreach (Int32 item in ArrayField) {
            total += item;
        }

        return total;
    }
}