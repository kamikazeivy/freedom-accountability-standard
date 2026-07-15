# Archivist — Android client

Kotlin + Jetpack Compose. Targets a self-hosted Archivist backend (see
`../backend`). See `../docs/ARCHITECTURE.md` for the full design.

## Requirements

- Android Studio (Koala+) or the command-line Android SDK, compileSdk 34.
- A running backend (see `../backend/README.md`) reachable from the device/emulator.
  The emulator default (`10.0.2.2:8000`) is set in `app/build.gradle.kts`
  (`ARCHIVIST_BASE_URL`); change it for a physical device or real deployment.

## What's real vs. stubbed in this pass

Real: Compose navigation shell (Library/Search/Librarian/Import tabs), Room
local cache + offline upload queue, WorkManager-backed resumable upload,
share-sheet capture (`capture/ShareReceiverActivity.kt`), EXIF GPS/timestamp
extraction (`capture/GpsExifExtractor.kt`), SMS Backup & Restore XML / call-log
CSV file picking and upload to the backend's import endpoints.

Stubbed / not yet implemented (see `docs/ARCHITECTURE.md` section 7):
Gmail OAuth import, Google Drive mirror trigger UI, login/register screens
(the backend auth endpoints exist; there's no client UI for them yet —
`ArchivistApi` calls will 401 until a token is wired into an auth
interceptor), in-app voice-memo recording screen.

## Build

```bash
./gradlew assembleDebug
```

(Gradle wrapper jar isn't checked in here — run `gradle wrapper` once with a
local Gradle install, or open the project in Android Studio, which will
generate it.)
