"""Server-side EXIF fallback. The Android client extracts EXIF GPS/timestamp
client-side too (see android capture/GpsExifExtractor.kt) so the item can be
tagged before upload, but this exists so any item uploaded via the raw
`/items` endpoint (bypassing the client's own extraction) still gets its
location backfilled during processing.
"""

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO

from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS


@dataclass
class ExifResult:
    lat: float | None
    lon: float | None
    captured_at: datetime | None


def _convert_to_degrees(value) -> float:
    d, m, s = value
    return float(d) + float(m) / 60.0 + float(s) / 3600.0


def extract_exif(image_bytes: bytes) -> ExifResult:
    try:
        image = Image.open(BytesIO(image_bytes))
        raw_exif = image._getexif()  # type: ignore[attr-defined]
    except Exception:
        return ExifResult(lat=None, lon=None, captured_at=None)

    if not raw_exif:
        return ExifResult(lat=None, lon=None, captured_at=None)

    exif = {TAGS.get(k, k): v for k, v in raw_exif.items()}

    captured_at = None
    if "DateTimeOriginal" in exif:
        try:
            captured_at = datetime.strptime(exif["DateTimeOriginal"], "%Y:%m:%d %H:%M:%S")
        except ValueError:
            captured_at = None

    lat = lon = None
    gps_info = exif.get("GPSInfo")
    if gps_info:
        gps = {GPSTAGS.get(k, k): v for k, v in gps_info.items()}
        if "GPSLatitude" in gps and "GPSLongitude" in gps:
            lat = _convert_to_degrees(gps["GPSLatitude"])
            if gps.get("GPSLatitudeRef") == "S":
                lat = -lat
            lon = _convert_to_degrees(gps["GPSLongitude"])
            if gps.get("GPSLongitudeRef") == "W":
                lon = -lon

    return ExifResult(lat=lat, lon=lon, captured_at=captured_at)
