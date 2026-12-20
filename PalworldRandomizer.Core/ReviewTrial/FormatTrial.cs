namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Review trial of the C# formatting keys of .editorconfig. Each marked line breaks one key.
/// </summary>
public static class FormatTrial {
    /// <summary>
    /// A total of the values, written against the formatting keys.
    /// </summary>
    public static int Faults(int[] values, bool flag) {
        int total = 0;

        try {
            total = values[0];
        }
        catch (IndexOutOfRangeException) {
            total = 1;
        }
        finally {
            total++;
        }

        if (flag) {
            total++;
        }
        else {
            total--;
        }

        var anonymous = new { First = 1, Second = 2 };
        Holder holder = new() { Value = 1, Inner = null };
        IEnumerable<int> query = from value in values where value > 0 select value;
        total += anonymous.First + holder.Value + query.Count();

        {
        total++;
        }

            {
                total++;
            }

        switch (total) {
            case 1:
            total++;
                break;
        case 2:
                total--;
                break;
            default:
                break;
        }

        if (total > 100) {
            goto done;
        }

        total++;
        done:
        total++;
        long widened = (long) total;
        int comma = Math.Max(total,1);
        string after = total. ToString();
        if(flag) {
            total++;
        }

        for (int i = 0;i < 2; i++) {
            total++;
        }

        int sum = total+values.Length;
        int before = Math.Max(total , 2);
        string dot = total .ToString();
        int square = values [0];
        for (int i = 0 ; i < 2; i++) {
            total++;
        }

        int[ ] empty = values;
        string call = total.ToString( );
        int named = Math.Abs (total);
        int spaced = Math.Abs( total );
        int grouped = ( total + 1 ) * 2;
        int bracket = values[ 0 ];
        total++; total--;
        return total + (int)widened + comma + after.Length + sum + before + dot.Length + square + empty.Length
            + call.Length + named + spaced + grouped + bracket + Empty( ) + Named (1) + Spaced( 1 );
    }

    /// <summary>
    /// One, with a space between its empty parentheses.
    /// </summary>
    public static int Empty( ) => 1;

    /// <summary>
    /// The value, with a space before its parentheses.
    /// </summary>
    public static int Named (int value) => value;

    /// <summary>
    /// The value, with spaces inside its parentheses.
    /// </summary>
    public static int Spaced( int value ) => value;
}

/// <summary>
/// A marker.
/// </summary>
public interface IMarker;

/// <summary>
/// A class with no space after the colon of its base list.
/// </summary>
public sealed class AfterColon :IMarker;

/// <summary>
/// A class with no space before the colon of its base list.
/// </summary>
public sealed class BeforeColon: IMarker;