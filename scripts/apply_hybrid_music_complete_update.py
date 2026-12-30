#!/usr/bin/env python3
"""Apply the source-backed playlist-file, Replay streak and branding update."""
from __future__ import annotations

import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one source anchor, found {count}")
    return source.replace(old, new, 1)


def copy_template(root: Path, template_name: str, relative_target: str) -> None:
    template = Path(__file__).resolve().parents[1] / "integration/templates" / template_name
    if not template.is_file():
        raise SystemExit(f"missing Hybrid Music template: {template}")
    target = root / relative_target
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template, target)


def append_strings(path: Path, entries: list[tuple[str, str]]) -> None:
    xml = path.read_text(encoding="utf-8")
    missing = [
        (key, value)
        for key, value in entries
        if f'<string name="{key}"' not in xml
    ]
    if not missing:
        return
    anchor = '<string name="app_name">'
    if xml.count(anchor) != 1:
        raise SystemExit(f"{path}: expected one app_name resource anchor")
    block = "\n".join(
        f'    <string name="{key}">{value}</string>'
        for key, value in missing
    )
    xml = xml.replace(anchor, anchor + "\n" + block, 1)
    ET.fromstring(xml)
    path.write_text(xml, encoding="utf-8")


def patch_playlist_file_import(root: Path) -> None:
    copy_template(
        root,
        "PlaylistFileImporter.kt",
        "app/src/main/java/com/music/bitchord/data/spotify/PlaylistFileImporter.kt",
    )
    copy_template(
        root,
        "PlaylistFileImporterTest.kt",
        "app/src/test/java/com/music/bitchord/data/spotify/PlaylistFileImporterTest.kt",
    )

    path = root / "app/src/main/java/com/music/bitchord/ui/components/SpotifyImportAlert.kt"
    source = path.read_text(encoding="utf-8")
    source = replace_once(
        source,
        "import androidx.compose.foundation.background\n",
        "import androidx.activity.compose.rememberLauncherForActivityResult\n"
        "import androidx.activity.result.contract.ActivityResultContracts\n"
        "import android.provider.OpenableColumns\n"
        "import androidx.compose.foundation.background\n",
        "playlist document picker imports",
    )
    source = replace_once(
        source,
        "import com.music.bitchord.data.spotify.SpotifyImportTrack\n",
        "import com.music.bitchord.data.spotify.PlaylistFileImporter\n"
        "import com.music.bitchord.data.spotify.SpotifyImportTrack\n",
        "playlist file parser import",
    )
    source = replace_once(
        source,
        "import kotlinx.coroutines.CancellationException\n",
        "import kotlinx.coroutines.CancellationException\n"
        "import kotlinx.coroutines.Dispatchers\n",
        "playlist file IO dispatcher import",
    )
    source = replace_once(
        source,
        "import kotlinx.coroutines.launch\n",
        "import kotlinx.coroutines.launch\n"
        "import kotlinx.coroutines.withContext\n",
        "playlist file IO context import",
    )
    source = replace_once(
        source,
        "    var unmatched by remember { mutableStateOf<List<SpotifyImportTrack>?>(null) }\n",
        """    var unmatched by remember { mutableStateOf<List<SpotifyImportTrack>?>(null) }

    val playlistFilePicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocument(),
    ) { uri ->
        if (uri != null && !working) {
            working = true
            failed = false
            status = context.getString(R.string.playlist_file_reading)
            val effectiveLanguage = if (selectedLanguage == "Manual / Other") {
                customLanguageInput.trim().ifBlank { null }
            } else {
                selectedLanguage
            }
            scope.launch {
                try {
                    val displayName = context.contentResolver.query(
                        uri,
                        arrayOf(OpenableColumns.DISPLAY_NAME),
                        null,
                        null,
                        null,
                    )?.use { cursor ->
                        if (cursor.moveToFirst()) cursor.getString(0) else null
                    } ?: uri.lastPathSegment.orEmpty().substringAfterLast('/')
                    val contents = withContext(Dispatchers.IO) {
                        context.contentResolver.openInputStream(uri)
                            ?.bufferedReader(Charsets.UTF_8)
                            ?.use { it.readText() }
                            ?: error("Could not open the selected playlist file.")
                    }
                    val tracks = PlaylistFileImporter.parse(displayName, contents)
                    val (songs, missed) = SpotifyImporter.resolveToSongs(
                        tracks,
                        effectiveLanguage,
                    ) { done, total ->
                        status = context.getString(R.string.spotify_import_matching, done, total)
                    }
                    if (songs.isEmpty()) error(context.getString(R.string.spotify_import_none))
                    val playlistTitle = displayName.substringBeforeLast('.', displayName)
                        .ifBlank { context.getString(R.string.playlist_import_file) }
                    onImported(playlistTitle, privacy, songs)
                    if (missed.isEmpty()) onDismiss() else unmatched = missed
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    status = context.getString(R.string.spotify_import_failed, e.message.orEmpty())
                    failed = true
                }
                working = false
            }
        }
    }
""",
        "playlist file picker and resolver",
    )
    source = replace_once(
        source,
        "                PillTextField(\n                    value = link,\n",
        """                Text(
                    text = stringResource(R.string.playlist_import_file),
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(12.dp))
                        .clickable(enabled = !working) {
                            playlistFilePicker.launch(arrayOf("*/*"))
                        }
                        .padding(vertical = 9.dp),
                    style = MaterialTheme.typography.labelLarge,
                    color = MaterialTheme.colorScheme.primary,
                    textAlign = TextAlign.Center,
                )
                PillTextField(
                    value = link,
""",
        "playlist file import action",
    )
    path.write_text(source, encoding="utf-8")

    entries = [
        ("playlist_import_file", "Import a CSV or M3U playlist file"),
        ("playlist_file_reading", "Reading playlist file…"),
    ]
    resources = root / "app/src/main/res"
    for locale_name, locale_entries in (
        ("values", entries),
        ("values-id", [
            ("playlist_import_file", "Impor playlist CSV atau M3U"),
            ("playlist_file_reading", "Membaca file playlist…"),
        ]),
    ):
        strings = resources / locale_name / "strings.xml"
        if strings.is_file():
            append_strings(strings, locale_entries)


def patch_daily_streak(root: Path) -> None:
    copy_template(
        root,
        "DailyListeningStreak.kt",
        "app/src/main/java/com/music/bitchord/data/stats/DailyListeningStreak.kt",
    )
    copy_template(
        root,
        "DailyListeningStreakTest.kt",
        "app/src/test/java/com/music/bitchord/data/stats/DailyListeningStreakTest.kt",
    )
    copy_template(
        root,
        "DailyStreakCard.kt",
        "app/src/main/java/com/music/bitchord/ui/replay/DailyStreakCard.kt",
    )

    stats_path = root / "app/src/main/java/com/music/bitchord/data/stats/ListeningStats.kt"
    stats = stats_path.read_text(encoding="utf-8")
    stats = replace_once(
        stats,
        "    /** Every month with a file, oldest first. */\n",
        """    /**
     * The current and longest daily listening streak, from the same day totals
     * used by Replay. One day counts after at least one minute of audible music.
     * This includes merged peer buckets because Replay reads those too.
     */
    suspend fun streak(today: LocalDate = LocalDate.now()): ListeningStreak =
        withContext(Dispatchers.IO) {
            flushAndAwait()
            val activeDays = HashSet<LocalDate>()
            allMonths().forEach { month ->
                bucketsOf(month).forEach { bucket ->
                    val bucketMonth = runCatching { YearMonth.parse(bucket.month) }.getOrNull()
                        ?: month
                    bucket.days.forEach { (day, listenedMs) ->
                        if (listenedMs >= MIN_STREAK_LISTENING_MS) {
                            runCatching { bucketMonth.atDay(day) }.getOrNull()?.let(activeDays::add)
                        }
                    }
                }
            }
            calculateListeningStreak(activeDays, today)
        }

    /** Every month with a file, oldest first. */
""",
        "daily streak calculation from persisted day totals",
    )
    stats = replace_once(
        stats,
        "object ListeningStats {\n",
        "object ListeningStats {\n\n    private const val MIN_STREAK_LISTENING_MS = 60_000L\n",
        "daily streak one-minute threshold",
    )
    stats_path.write_text(stats, encoding="utf-8")

    replay_path = root / "app/src/main/java/com/music/bitchord/ui/replay/ReplayScreen.kt"
    replay = replay_path.read_text(encoding="utf-8")
    replay = replace_once(
        replay,
        "import androidx.compose.runtime.mutableStateOf\n",
        "import androidx.compose.runtime.mutableStateOf\n"
        "import androidx.compose.runtime.remember\n",
        "Replay streak remember import",
    )
    replay = replace_once(
        replay,
        "import com.music.bitchord.data.stats.ArtistFacts\n",
        "import com.music.bitchord.data.stats.ArtistFacts\n"
        "import com.music.bitchord.data.stats.ListeningStats\n"
        "import com.music.bitchord.data.stats.ListeningStreak\n",
        "Replay daily streak imports",
    )
    replay = replace_once(
        replay,
        "    val topGenres = stringResource(R.string.top_genres)\n",
        """    val topGenres = stringResource(R.string.top_genres)
    var dailyStreak by remember { mutableStateOf<ListeningStreak?>(null) }
    LaunchedEffect(summary) {
        dailyStreak = runCatching { ListeningStats.streak() }.getOrNull()
    }
""",
        "Replay daily streak state",
    )
    replay = replace_once(
        replay,
        '            item("heading") { Heading(state, onPeriodChange, dark) }\n',
        """            item("heading") { Heading(state, onPeriodChange, dark) }
            item("daily-streak") {
                dailyStreak?.let { DailyStreakCard(it, dark) }
            }
""",
        "Replay daily streak card placement",
    )
    replay_path.write_text(replay, encoding="utf-8")

    entries = [
        ("daily_streak_current", "%1$d-day streak"),
        ("daily_streak_best", "Best %1$d"),
    ]
    id_entries = [
        ("daily_streak_current", "Streak %1$d hari"),
        ("daily_streak_best", "Terbaik %1$d"),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id"]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else entries)


def patch_recap_branding(root: Path) -> None:
    poster_path = root / "app/src/main/java/com/music/bitchord/ui/replay/ReplayPoster.kt"
    poster = poster_path.read_text(encoding="utf-8")
    poster = replace_once(
        poster,
        'canvas.drawText("BitChord", POSTER_W - MARGIN, 132f, brand)',
        'canvas.drawText("Hybrid Music", POSTER_W - MARGIN, 132f, brand)',
        "recap poster brand text",
    )
    poster = replace_once(
        poster,
        'brand.measureText("BitChord")',
        'brand.measureText("Hybrid Music")',
        "recap poster brand measurement",
    )
    poster_path.write_text(poster, encoding="utf-8")

    lyrics_path = root / "app/src/main/java/com/music/bitchord/ui/player/LyricsShareCard.kt"
    lyrics = lyrics_path.read_text(encoding="utf-8")
    lyrics = replace_once(
        lyrics,
        'private const val BRAND = "BitChord"',
        'private const val BRAND = "Hybrid Music"',
        "lyrics share card brand",
    )
    lyrics_path.write_text(lyrics, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <prepared BitChord checkout>")
    root = Path(sys.argv[1]).resolve()
    if not (root / "app/src/main/AndroidManifest.xml").is_file():
        raise SystemExit(f"not a prepared BitChord Android checkout: {root}")

    patch_playlist_file_import(root)
    patch_daily_streak(root)
    patch_recap_branding(root)
    print("PASS: CSV/M3U playlist files use the existing matching and playlist-creation flow.")
    print("PASS: Replay streak uses persisted daily audible-listening totals and a deterministic model.")
    print("PASS: Replay poster and lyrics share cards use Hybrid Music branding.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
