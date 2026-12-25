import shutil
import subprocess
import tempfile
from pathlib import Path

from driver.driver_error import DriverError

# The archive of a version of .NET for a system.
DOTNET_ARCHIVE = "https://builds.dotnet.microsoft.com/dotnet/Runtime/{0}/dotnet-runtime-{0}-{1}.tar.gz"

# The seconds in which a whole archive has to come.
DOWNLOAD_SECONDS = 120


# Downloads the archive at the address and unpacks it into the folder. Fails with the address and the reason that curl
# gives when the download fails or takes longer than the limit.
def unpack_archive(address: str, folder: Path, limit_seconds: float = DOWNLOAD_SECONDS) -> None:
    with tempfile.TemporaryDirectory() as downloads:
        archive = Path(downloads, "archive.tar.gz")
        download = subprocess.run(["curl", "--fail", "--silent", "--show-error", "--max-time", str(limit_seconds),
            "--output", str(archive), address], stderr=subprocess.PIPE, text=True)

        if download.returncode != 0:
            raise DriverError(f"{address} could not be downloaded: {download.stderr.strip()}")

        shutil.unpack_archive(archive, folder, filter="data")
