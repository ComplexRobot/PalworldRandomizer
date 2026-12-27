using System.IO;
using CUE4Parse.UE4.Exceptions;
using IniParser.Exceptions;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Opens the game files with CUE4Parse, reports the state of each, and loads the game data with the icons going to
/// <paramref name="icons"/>.
/// </summary>
/// <param name="icons">The store that the icon PNG files go to.</param>
public sealed class GameFileLoader(IIconStore icons) : IGameFileLoader {
    /// <summary>
    /// The largest mapping file in bytes that <see cref="Open"/> reads. A longer one is unreadable and is not read.
    /// </summary>
    public const long MappingsLimit = 64 * 1024 * 1024;

    /// <summary>The result of a check that passed.</summary>
    private static readonly FileCheck _passedCheck = new(GameFileState.Passed, null);

    /// <summary>The result for a mapping file that was read but not tested, because the archive did not pass.</summary>
    private static readonly FileCheck _notTestedCheck = new(GameFileState.NotTested, null);

    /// <inheritdoc/>
    public VfsFileProvider Open(Func<Stream> archive, Func<Stream> mappings, string savedGameVersion,
        CancellationToken stop) {
        VfsFileProvider files = new(icons);
        bool passed = false;

        try {
            CheckFiles(files, archive, mappings, savedGameVersion, stop);
            passed = true;
            return files;
        } finally {
            if (!passed) {
                files.Dispose();
            }
        }
    }

    /// <inheritdoc/>
    public Data Load(VfsFileProvider files) {
        SaveWeaponIcons(files);
        var data = Data.Load(files);

        // CUE4Parse drops the exception of a failed read, so the data can lack what the read had to give.
        return files.ReadFailure is IOException failure
            ? throw new InvalidDataException("The system stopped giving the archive.", failure)
            : data;
    }

    /// <summary>
    /// Reads both files into <paramref name="files"/> and checks them, alone and together. Throws
    /// <see cref="GameFileException"/> with the state of each file when either did not pass.
    /// </summary>
    private static void CheckFiles(VfsFileProvider files, Func<Stream> archive, Func<Stream> mappings,
        string savedGameVersion, CancellationToken stop) {
        FileCheck mappingsCheck = CheckMappings(files, mappings, stop);
        FileCheck archiveCheck = CheckArchive(files, archive, savedGameVersion, stop);

        if (mappingsCheck.State is GameFileState.Passed && archiveCheck.State is GameFileState.Passed) {
            mappingsCheck = Check(() => CheckCharacterTables(files), GameFileState.OutOfDate);
        }

        // CUE4Parse drops the exception of a read that was stopped or failed, so a check after it blames the content.
        stop.ThrowIfCancellationRequested();

        if (files.ReadFailure is IOException readFailure) {
            archiveCheck = new(GameFileState.Unopened, readFailure);
        }

        if (archiveCheck.State is not GameFileState.Passed
            && mappingsCheck.State is GameFileState.Passed or GameFileState.OutOfDate) {
            mappingsCheck = _notTestedCheck;
        }

        Exception?[] found = [archiveCheck.Failure, mappingsCheck.Failure];
        Exception[] failures = [.. found.OfType<Exception>()];

        if (failures.Length > 0) {
            throw new GameFileException(archiveCheck.State, mappingsCheck.State, files.GameVersion,
                failures.Length == 1 ? failures[0] : new AggregateException(failures));
        }
    }

    /// <summary>
    /// Opens a game file with <paramref name="open"/>, which runs on another thread, so that <paramref name="stop"/>
    /// also ends the wait for a drive that does not answer. A file that opens after that is closed again. Throws
    /// <see cref="IOException"/> when the system does not open the file.
    /// </summary>
    private static StreamArchive OpenFile(Func<Stream> open, CancellationToken stop) {
        stop.ThrowIfCancellationRequested();
        var opening = Task.Run(open, CancellationToken.None);

        try {
            return new(opening.WaitAsync(stop).GetAwaiter().GetResult(), stop);
        } catch (OperationCanceledException) {
            _ = opening.ContinueWith(late => late.Result.Dispose(), CancellationToken.None,
                TaskContinuationOptions.OnlyOnRanToCompletion, TaskScheduler.Default);
            throw;
        } catch (UnauthorizedAccessException failure) {
            throw new IOException(failure.Message, failure);
        } catch (ArgumentException failure) {
            throw new IOException(failure.Message, failure);
        } catch (NotSupportedException failure) {
            throw new IOException(failure.Message, failure);
        }
    }

    /// <summary>
    /// Opens, reads and closes the mapping file and parses it as that of <paramref name="files"/>. A file longer than
    /// <see cref="MappingsLimit"/> and bytes that are no mapping file are unreadable.
    /// </summary>
    private static FileCheck CheckMappings(VfsFileProvider files, Func<Stream> open, CancellationToken stop) =>
        CheckOpening(() => {
            byte[] bytes = ReadMappings(open, stop);
            return Check(() => files.MappingsContainer = new BytesUsmapTypeMappingsProvider(bytes),
                GameFileState.Unreadable);
        });

    /// <summary>
    /// Returns every byte of the mapping file and closes it. Throws <see cref="InvalidDataException"/> without reading
    /// when the file is longer than <see cref="MappingsLimit"/>.
    /// </summary>
    private static byte[] ReadMappings(Func<Stream> open, CancellationToken stop) {
        using StreamArchive mappings = OpenFile(open, stop);

        if (mappings.Length > MappingsLimit) {
            throw new InvalidDataException(
                $"The mapping file has {mappings.Length} bytes, more than the limit of {MappingsLimit}.");
        }

        byte[] bytes = new byte[mappings.Length];
        mappings.ReadAt(0, bytes, 0, bytes.Length);
        return bytes;
    }

    /// <summary>
    /// Opens the archive, mounts it in <paramref name="files"/> and reads the game version from it. An archive that
    /// mounts nothing or has no game version is unreadable.
    /// </summary>
    private static FileCheck CheckArchive(VfsFileProvider files, Func<Stream> open, string savedGameVersion,
        CancellationToken stop) =>
        CheckOpening(() => {
            files.MountArchive(OpenFile(open, stop));
            files.ReadGameVersion(savedGameVersion);
            return _passedCheck;
        });

    /// <summary>
    /// Runs <paramref name="check"/>, which opens a file and returns its state. The file is unopened when the system
    /// does not give it, and unreadable when the check finds its content wrong.
    /// </summary>
    private static FileCheck CheckOpening(Func<FileCheck> check) {
        try {
            return check();
        } catch (IOException failure) {
            return new(GameFileState.Unopened, failure);
        } catch (InvalidDataException failure) {
            return new(GameFileState.Unreadable, failure);
        } catch (ParsingException failure) {
            return new(GameFileState.Unreadable, failure);
        }
    }

    /// <summary>
    /// Runs <paramref name="read"/>, which lets CUE4Parse read content that can hold any bytes, and gives the file the
    /// state <paramref name="failed"/> when the content is wrong. CUE4Parse hardly checks what it reads, so wrong
    /// content shows as one of many exceptions.
    /// </summary>
    private static FileCheck Check(Action read, GameFileState failed) {
        try {
            read();
            return _passedCheck;
        } catch (ParserException failure) {
            return new(failed, failure);
        } catch (InvalidDataException failure) {
            return new(failed, failure);
        } catch (IOException failure) {
            return new(failed, failure);
        } catch (KeyNotFoundException failure) {
            return new(failed, failure);
        } catch (InvalidCastException failure) {
            return new(failed, failure);
        } catch (ArgumentException failure) {
            return new(failed, failure);
        } catch (IndexOutOfRangeException failure) {
            return new(failed, failure);
        } catch (NullReferenceException failure) {
            return new(failed, failure);
        } catch (ArithmeticException failure) {
            return new(failed, failure);
        } catch (OutOfMemoryException failure) {
            return new(failed, failure);
        }
    }

    /// <summary>
    /// Builds a <see cref="CharacterData"/> from every row of the two character tables. Throws when a table cannot be
    /// read to its end or has no rows, and when a column is missing, has no value or has another type.
    /// </summary>
    private static void CheckCharacterTables(VfsFileProvider files) {
        CheckCharacterTable(files, GameArchive.MonsterTable);
        CheckCharacterTable(files, GameArchive.HumanTable);
    }

    /// <summary>
    /// Builds a <see cref="CharacterData"/> from every row of the character table at <paramref name="table"/>. Throws
    /// <see cref="InvalidDataException"/> when the table has no rows.
    /// </summary>
    private static void CheckCharacterTable(VfsFileProvider files, string table) {
        List<CharacterData> characters =
            [.. files.LoadDataTable(table).Values.Select(row => new CharacterData(row.Properties))];

        if (characters.Count == 0) {
            throw new InvalidDataException($"The table '{table}' has no rows.");
        }
    }

    /// <summary>
    /// Saves each weapon icon texture of <paramref name="files"/> as a PNG file in the weapon icon folder of the icon
    /// store, one at a time.
    /// </summary>
    private static void SaveWeaponIcons(VfsFileProvider files) {
        Lock saveLock = new();

        Parallel.ForEach(files.Files.Keys, key => {
            if (GameArchive.WeaponIconRegex().IsMatch(key)) {
                lock (saveLock) {
                    files.SaveTexturePng(key, UAssetData.WeaponIconPath(), files.GameVersionUpdated);
                }
            }
        });
    }

    /// <summary>
    /// The state a check gave one of the files and the failure it met, if any.
    /// </summary>
    /// <param name="State">The state of the file.</param>
    /// <param name="Failure">The exception that made the file fail, or null when it passed or was not tested.</param>
    private sealed record FileCheck(GameFileState State, Exception? Failure);
}