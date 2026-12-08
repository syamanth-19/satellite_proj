"""Past orbit data for one object.

Space-Track allows an object's history to be downloaded ONCE, ever, and then it must be
kept. So the file written here is never fetched again. Newer orbit data is appended from
the regular catalog downloads.
"""

import json
import time
from pathlib import Path

from . import spacetrack

DAYS = 180
RETRY_SECONDS = 60 * 60


class HistoryUnavailable(Exception):
    pass


class History:
    def __init__(self, folder: Path, env_file: Path, query=spacetrack.query):
        self.folder = folder
        self.env_file = env_file
        self.query = query
        self.failed: dict[int, float] = {}

    def _file(self, norad_id: int) -> Path:
        return self.folder / f"{int(norad_id)}.json"

    async def get(self, norad_id: int, latest: dict | None = None) -> list[dict]:
        file = self._file(norad_id)
        if not file.exists():
            if time.time() - self.failed.get(norad_id, 0) < RETRY_SECONDS:
                raise HistoryUnavailable("The last download failed. Try again in an hour.")
            try:
                rows = await self.query(
                    self.env_file,
                    f"/class/gp_history/NORAD_CAT_ID/{int(norad_id)}"
                    f"/EPOCH/%3Enow-{DAYS}/orderby/EPOCH%20asc",
                )
            except Exception as error:
                self.failed[norad_id] = time.time()
                raise HistoryUnavailable(str(error) or "Space-Track did not answer.")
            records = [r for row in rows if (r := spacetrack.normalise(row))]
            if not records:
                self.failed[norad_id] = time.time()
                raise HistoryUnavailable("Space-Track has no history for this object.")
            self._write(file, records)
        return self.append(norad_id, latest)

    def append(self, norad_id: int, latest: dict | None) -> list[dict]:
        """Adds newer orbit data to a stored history. Does nothing if none is stored."""
        file = self._file(norad_id)
        if not file.exists():
            return []
        records = json.loads(file.read_text())
        if latest and latest["EPOCH"] > records[-1]["EPOCH"]:
            records.append(latest)
            self._write(file, records)
        return records

    def stored(self) -> list[int]:
        return [int(file.stem) for file in self.folder.glob("*.json")]

    def _write(self, file: Path, records: list[dict]) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        temporary = file.with_suffix(".tmp")
        temporary.write_text(json.dumps(records))
        temporary.replace(file)
