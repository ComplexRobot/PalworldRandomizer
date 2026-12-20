namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Review trial of #307: spacing, new line and case block faults in several statement kinds. Never lands.
/// </summary>
public static class FormatGapTrial {
    /// <summary>
    /// A field declared with the documented extra spaces.
    /// </summary>
    private static readonly int    _field    =    0   ;

    /// <summary>
    /// The spacing faults in local declarations.
    /// </summary>
    public static object[] Declarations(int x, int[] values) {
        int d01 = x+1;
        int d02 = Math.Max(x,1);
        int d03 = Math.Max(x , 1);
        string d04 = x. ToString();
        string d05 = x .ToString();
        long d06 = (long) x;
        int d07 = values [0];
        Type d08 = typeof(int[ ]);
        int d09 = ( x + 1 ) * 2;
        int d10 = values[ 0 ];
        string d11 = x.ToString( );
        int d12 = Math.Abs (x);
        int d13 = Math.Abs( x );
        int    d14    =   0   ;
        int[ ] d15 = values;
        return [d01, d02, d03, d04, d05, d06, d07, d08, d09, d10, d11, d12, d13, d14, d15, _field];
    }

    /// <summary>
    /// The spacing faults in assignments.
    /// </summary>
    public static List<object> Assignments(int x, int[] values) {
        List<object> results = [];
        object result;
        result = x+1;
        results.Add(result);
        result = Math.Max(x,1);
        results.Add(result);
        result = Math.Max(x , 1);
        results.Add(result);
        result = x. ToString();
        results.Add(result);
        result = x .ToString();
        results.Add(result);
        result = (long) x;
        results.Add(result);
        result = values [0];
        results.Add(result);
        result = typeof(int[ ]);
        results.Add(result);
        result = ( x + 1 ) * 2;
        results.Add(result);
        result = values[ 0 ];
        results.Add(result);
        result = x.ToString( );
        results.Add(result);
        result = Math.Abs (x);
        results.Add(result);
        result = Math.Abs( x );
        results.Add(result);
        result    =   0   ;
        results.Add(result);
        return results;
    }

    /// <summary>
    /// The spacing faults in return statements.
    /// </summary>
    public static object Returns(int selector, int x, int[] values) {
        if (selector == 1) {
            return x+1;
        }

        if (selector == 2) {
            return Math.Max(x,1);
        }

        if (selector == 3) {
            return Math.Max(x , 1);
        }

        if (selector == 4) {
            return x. ToString();
        }

        if (selector == 5) {
            return x .ToString();
        }

        if (selector == 6) {
            return (long) x;
        }

        if (selector == 7) {
            return values [0];
        }

        if (selector == 8) {
            return typeof(int[ ]);
        }

        if (selector == 9) {
            return ( x + 1 ) * 2;
        }

        if (selector == 10) {
            return values[ 0 ];
        }

        if (selector == 11) {
            return x.ToString( );
        }

        if (selector == 12) {
            return Math.Abs (x);
        }

        if (selector == 13) {
            return Math.Abs( x );
        }

        if (selector == 14) {
            return       0   ;
        }

        return 0;
    }

    /// <summary>
    /// Anonymous types, object initializers and queries on one line and in the documented multi-line form.
    /// </summary>
    public static List<object> NewLines(int[] values) {
        var anonymousOneLine = new { A = 3, B = 4 };
        var initializerOneLine = new Pair() { A = 3, B = 4 };
        Pair implicitOneLine = new() { A = 3, B = 4 };
        var queryOneLine = from a in values from b in values select a * b;
        var anonymousMultiLine = new {
            A = 3, B = 4
        };
        var initializerMultiLine = new Pair() {
            A = 3, B = 4
        };
        var queryMultiLine = from a in values from b in values
            select a * b;
        List<object> results = [anonymousOneLine, initializerOneLine, implicitOneLine, queryOneLine,
            anonymousMultiLine, initializerMultiLine, queryMultiLine];
        object result;
        result = new { A = 3, B = 4 };
        results.Add(result);
        result = new Pair() { A = 3, B = 4 };
        results.Add(result);
        Pair pair;
        pair = new() { A = 3, B = 4 };
        results.Add(pair);
        result = from a in values from b in values select a * b;
        results.Add(result);
        result = new {
            A = 3, B = 4
        };
        results.Add(result);
        result = new Pair() {
            A = 3, B = 4
        };
        results.Add(result);
        result = from a in values from b in values
            select a * b;
        results.Add(result);
        return results;
    }

    /// <summary>
    /// Case blocks: the documented false shape, the documented true shape and a brace on the label line.
    /// </summary>
    public static int CaseBlocks(int x) {
        int number = 0;

        switch (x) {
            case 0:
            {
                number++;
                break;
            }
            case 1:
                {
                    number--;
                    break;
                }
            case 2: {
                number += 2;
                break;
            }
            default:
                break;
        }

        return number;
    }

    /// <summary>
    /// Two values that object initializers set.
    /// </summary>
    public sealed class Pair {
        /// <summary>
        /// The first value.
        /// </summary>
        public int A { get; set; }

        /// <summary>
        /// The second value.
        /// </summary>
        public int B { get; set; }
    }
}