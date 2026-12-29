import shutil
import subprocess
import tempfile
from pathlib import Path

from driver.driver_error import DriverError

# The archive of a version of .NET for a system.
DOTNET_ARCHIVE = "https://builds.dotnet.microsoft.com/dotnet/Runtime/{0}/dotnet-runtime-{0}-{1}.tar.gz"

# The seconds in which a try has to bring the whole archive, and after which no new try starts.
DOWNLOAD_SECONDS = 120

# The seconds between the end of a failed try and the start of the next one.
RETRY_SECONDS = 1

# What curl writes before the reason of each failed try.
REASON_START = "curl: "


# Downloads the archive at the address and unpacks it into the folder. Tries a failed download again until the limit has
# passed since the first try began. Each try may take as long as the limit, so the download ends within twice the limit.
# When no try succeeds, fails with the address and the reason that curl gives for the last one.
def unpack_archive(address: str, folder: Path, limit_seconds: int = DOWNLOAD_SECONDS) -> None:
    # curl compares the time with --retry-max-time before it waits for the next try, so the wait comes off the limit.
    # --retry needs a number of tries. At most one new try starts a second, so the time runs out before this number
    # does. With a limit of one second both are 0. curl then takes the time as unlimited, but the number allows no try.
    retry_limit = str(limit_seconds - RETRY_SECONDS)

    with tempfile.TemporaryDirectory() as downloads:
        archive = Path(downloads, "archive.tar.gz")
        download = subprocess.run(["curl", "--fail", "--silent", "--show-error", "--max-time", str(limit_seconds),
            "--retry", retry_limit, "--retry-max-time", retry_limit, "--retry-delay", str(RETRY_SECONDS),
            "--retry-all-errors", "--output", str(archive), address], stderr=subprocess.PIPE, text=True)

        if download.returncode != 0:
            reason = download.stderr.rpartition(REASON_START)[2].strip()
            raise DriverError(f"{address} could not be downloaded: {reason}")

        shutil.unpack_archive(archive, folder, filter="data")
