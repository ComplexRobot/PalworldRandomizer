using System.IO;
using CUE4Parse.UE4.Exceptions;
using OffiUtils;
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
    public VfsFileProvider Open(RandomAccessStream archive, RandomAccessStream mappings, string savedGameVersion) {
        VfsFileProvider files = new(icons);
        FileCheck mappingsCheck = ReadMappings(files, mappings);
        FileCheck archiveCheck = MountArchive(files, archive, savedGameVersion);
        FileCheck pairCheck = (mappingsCheck.State, archiveCheck.State) switch {
            (not GameFileState.Passed, _) => mappingsCheck,
            (_, not GameFileState.Passed) => _notTestedCheck,
            _ => CheckCharacterTables(files),
        };
        Exception? failure = mappingsCheck.Failure ?? archiveCheck.Failure ?? pairCheck.Failure;

        if (failure is not null) {
            files.Dispose();
            throw new GameFileException(archiveCheck.State, pairCheck.State, failure);
        }

        return files;
    }

    /// <inheritdoc/>
    public Data Load(VfsFileProvider files) {
        SaveWeaponIcons(files);
        return Data.Load(files);
    }

    /// <summary>
    /// Parses <paramref name="mappings"/> as the mapping file of <paramref name="files"/>. A stream longer than
    /// <see cref="MappingsLimit"/>, one that ends before its length and bytes that are no mapping file are unreadable.
    /// </summary>
    private static FileCheck ReadMappings(VfsFileProvider files, RandomAccessStream mappings) {
        try {
            files.MappingsContainer = new BytesUsmapTypeMappingsProvider(ReadWhole(mappings));
            return _passedCheck;
        } catch (InvalidDataException failure) {
            return new(GameFileState.Unreadable, failure);
        } catch (ParserException failure) {
            return new(GameFileState.Unreadable, failure);
        }
    }

    /// <summary>
    /// Returns every byte of <paramref name="stream"/>. Throws <see cref="InvalidDataException"/> without reading when
    /// the stream is longer than <see cref="MappingsLimit"/>, and when it ends before its length.
    /// </summary>
    private static byte[] ReadWhole(RandomAccessStream stream) {
        if (stream.Length > MappingsLimit) {
            throw new InvalidDataException(
                $"The mapping file has {stream.Length} bytes, more than the limit of {MappingsLimit}.");
        }

        byte[] bytes = new byte[stream.Length];
        int total = 0;
        int read;

        do {
            read = stream.ReadAt(total, bytes, total, bytes.Length - total);
            total += read;
        } while (read != 0 && total < bytes.Length);

        if (total < bytes.Length) {
            throw new InvalidDataException($"The mapping file ended after {total} of its {bytes.Length} bytes.");
        }

        return bytes;
    }

    /// <summary>
    /// Registers and mounts <paramref name="archive"/> in <paramref name="files"/> and reads the game version from it.
    /// An archive that mounts nothing or has no game version is unreadable.
    /// </summary>
    private static FileCheck MountArchive(VfsFileProvider files, RandomAccessStream archive, string savedGameVersion) {
        try {
            files.RegisterVfs(GameArchive.ArchiveName, [archive]);

            if (files.Mount() == 0) {
                throw new InvalidDataException("The archive holds nothing that can be mounted.");
            }

            files.ReadGameVersion(savedGameVersion);
            return _passedCheck;
        } catch (InvalidDataException failure) {
            return new(GameFileState.Unreadable, failure);
        }
    }

    /// <summary>
    /// Builds a <see cref="CharacterData"/> from every row of the two character tables. The mapping file is out of
    /// date when a table cannot be loaded or has no rows, or when a column is missing, has no value or has another
    /// type.
    /// </summary>
    private static FileCheck CheckCharacterTables(VfsFileProvider files) {
        try {
            CheckCharacterTable(files, GameArchive.MonsterTable);
            CheckCharacterTable(files, GameArchive.HumanTable);
            return _passedCheck;
        } catch (InvalidDataException failure) {
            return new(GameFileState.OutOfDate, failure);
        } catch (KeyNotFoundException failure) {
            return new(GameFileState.OutOfDate, failure);
        } catch (InvalidCastException failure) {
            return new(GameFileState.OutOfDate, failure);
        }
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