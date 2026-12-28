using System.IO;
using CUE4Parse.UE4.Exceptions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Finds out whether CUE4Parse can read the content of a game file.
/// </summary>
internal static class ContentCheck {
    /// <summary>
    /// Runs <paramref name="read"/>, which lets CUE4Parse read content that can hold any bytes, and returns the failure
    /// that it met when the content is wrong, or null. CUE4Parse hardly checks what it reads, so wrong content shows as
    /// one of many exceptions.
    /// </summary>
    public static Exception? FailureOf(Action read) {
        try {
            read();
            return null;
        } catch (ParserException failure) {
            return failure;
        } catch (InvalidDataException failure) {
            return failure;
        } catch (IOException failure) {
            return failure;
        } catch (KeyNotFoundException failure) {
            return failure;
        } catch (InvalidCastException failure) {
            return failure;
        } catch (ArgumentException failure) {
            return failure;
        } catch (IndexOutOfRangeException failure) {
            return failure;
        } catch (NullReferenceException failure) {
            return failure;
        } catch (ArithmeticException failure) {
            return failure;
        } catch (OutOfMemoryException failure) {
            return failure;
        }
    }
}