using System.IO;
using Newtonsoft.Json;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Saves area lists as CSV in an <see cref="IGeneratedFileStore"/> and reads the newest one back.
/// </summary>
public static class AreaFiles {
    /// <summary>
    /// Saves the areas of a generation as CSV and its options, with the weights of
    /// <see cref="SettingValues.WithRaisedWeights"/>, as indented JSON in <paramref name="files"/>. A file error is
    /// logged, not thrown.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="settings">The randomizer options of the generation.</param>
    /// <param name="areaList">The generated areas.</param>
    /// <param name="files">The store for both files.</param>
    /// <param name="dateFormat">The format of the date in the names of both files.</param>
    public static void SaveGeneration(Data data, SettingValues settings, List<AreaData> areaList,
        IGeneratedFileStore files, string dateFormat) {
        try {
            files.SaveGeneration(dateFormat, FileModify.GenerateCsv(data, areaList),
                JsonConvert.SerializeObject(settings.WithRaisedWeights().Values, Formatting.Indented,
                    new JsonSerializerSettings { Converters = [new JsonWriterDecimal()] }));
        } catch (IOException exception) {
            UAssetData.LogException(exception);
        } catch (UnauthorizedAccessException exception) {
            UAssetData.LogException(exception);
        }
    }

    /// <summary>
    /// Saves <paramref name="areaList"/> as CSV in <paramref name="files"/>. A file error is logged, not thrown.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">The areas to back up.</param>
    /// <param name="files">The store for the backup.</param>
    /// <param name="dateFormat">The format of the date in the name of the backup.</param>
    public static void SaveBackup(Data data, List<AreaData> areaList, IGeneratedFileStore files, string dateFormat) {
        try {
            files.SaveBackup(dateFormat, FileModify.GenerateCsv(data, areaList));
        } catch (IOException exception) {
            UAssetData.LogException(exception);
        } catch (UnauthorizedAccessException exception) {
            UAssetData.LogException(exception);
        }
    }

    /// <summary>
    /// Loads the most recently written CSV of <paramref name="files"/>. A file error and an unknown character name are
    /// logged, not thrown.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">The current areas, returned when no CSV is loaded.</param>
    /// <param name="files">The store that holds the backups and the generations.</param>
    /// <returns>The areas read from the newest CSV, or <paramref name="areaList"/> when no CSV exists or reading it
    /// failed with a logged error.</returns>
    public static List<AreaData> RestoreNewest(Data data, List<AreaData> areaList, IGeneratedFileStore files) {
        try {
            return files.ReadNewestCsv() is string[] lines ? FileModify.ConvertCsv(data, lines) : areaList;
        } catch (IOException exception) {
            UAssetData.LogException(exception);
        } catch (UnauthorizedAccessException exception) {
            UAssetData.LogException(exception);
        } catch (UnknownCharacterNameException exception) {
            UAssetData.LogException(exception);
        }

        return areaList;
    }
}