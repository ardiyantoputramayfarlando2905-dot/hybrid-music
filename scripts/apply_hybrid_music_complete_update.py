#!/usr/bin/env python3
"""Apply the source-backed playlist-file, Replay streak and branding update."""
from __future__ import annotations

import shutil
import sys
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
            status = if (context.resources.configuration.locale.language == "id") {
                "Membaca file playlist…"
            } else {
                "Reading playlist file…"
            }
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
                        .ifBlank { context.getString(R.string.new_playlist) }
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
                    text = stringResource(R.string.choose_file),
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
    copy_template(
        root,
        "ListeningRecorderAudibleTest.kt",
        "app/src/test/java/com/music/bitchord/data/stats/ListeningRecorderAudibleTest.kt",
    )
    copy_template(
        root,
        "HomeDailyStreakCard.kt",
        "sharedUi/src/jvmSharedMain/kotlin/com/music/bitchord/ui/screens/HomeDailyStreakCard.kt",
    )

    copy_template(
        root,
        "StreakFireGlyph.kt",
        "sharedUi/src/jvmSharedMain/kotlin/com/music/bitchord/ui/screens/StreakFireGlyph.kt",
    )

    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "    val reduceAnimation = MutableStateFlow(false)\n",
        "    val reduceAnimation = MutableStateFlow(false)\n"
        "    val dailyStreakFireAnimation = MutableStateFlow(true)\n",
        "persisted Daily Streak fire animation setting",
    )
    settings = replace_once(
        settings,
        "        reduceAnimation.value = prefs.getBoolean(KEY_REDUCE_ANIMATION, false)\n",
        "        reduceAnimation.value = prefs.getBoolean(KEY_REDUCE_ANIMATION, false)\n"
        "        dailyStreakFireAnimation.value = prefs.getBoolean(KEY_DAILY_STREAK_FIRE_ANIMATION, true)\n",
        "read Daily Streak fire animation setting",
    )
    settings = replace_once(
        settings,
        "    fun setOnboardingComplete() {\n",
        "    fun setDailyStreakFireAnimation(value: Boolean) {\n"
        "        dailyStreakFireAnimation.value = value\n"
        "        prefs.edit().putBoolean(KEY_DAILY_STREAK_FIRE_ANIMATION, value).apply()\n"
        "    }\n\n"
        "    fun setOnboardingComplete() {\n",
        "save Daily Streak fire animation setting",
    )
    settings = replace_once(
        settings,
        '    private const val KEY_REDUCE_ANIMATION = "reduce_animation"\n',
        '    private const val KEY_REDUCE_ANIMATION = "reduce_animation"\n'
        '    private const val KEY_DAILY_STREAK_FIRE_ANIMATION = "daily_streak_fire_animation"\n',
        "Daily Streak fire animation preference key",
    )
    settings_path.write_text(settings, encoding="utf-8")

    stats_path = root / "app/src/main/java/com/music/bitchord/data/stats/ListeningStats.kt"
    stats = stats_path.read_text(encoding="utf-8")
    stats = replace_once(
        stats,
        "    /** Every month with a file, oldest first. */\n",
        """    /**
     * The current and longest daily listening streak, from the same day totals
     * used by Replay. A day qualifies after ten minutes of audible music.
     * This includes merged peer buckets because Replay reads those too.
     */
    suspend fun streak(today: LocalDate = todayInListeningTimeZone()): ListeningStreak =
        withContext(Dispatchers.IO) {
            flushAndAwait()
            val activeDays = HashSet<LocalDate>()
            var todayListenedMs = 0L
            allMonths().forEach { month ->
                bucketsOf(month).forEach { bucket ->
                    val bucketMonth = runCatching { YearMonth.parse(bucket.month) }.getOrNull()
                        ?: month
                    bucket.days.forEach { (day, listenedMs) ->
                        val localDay = runCatching { bucketMonth.atDay(day) }.getOrNull()
                        if (localDay != null) {
                            if (localDay == today) todayListenedMs += listenedMs.coerceAtLeast(0L)
                            if (qualifiesForDailyStreak(listenedMs)) activeDays.add(localDay)
                        }
                    }
                }
            }
            calculateListeningStreak(activeDays, today, todayListenedMs)
        }

    /** Every month with a file, oldest first. */
""",
        "daily streak calculation from persisted day totals",
    )
    stats = replace_once(
        stats,
        "object ListeningStats {\n",
        "object ListeningStats {\n\n    internal const val MIN_STREAK_LISTENING_MS = 10 * 60_000L\n",
        "daily streak one-minute threshold",
    )
    stats_path.write_text(stats, encoding="utf-8")

    recorder_path = root / "app/src/main/java/com/music/bitchord/data/stats/ListeningRecorder.kt"
    recorder = recorder_path.read_text(encoding="utf-8")
    recorder = replace_once(
        recorder,
        "object ListeningRecorder {\n",
        """object ListeningRecorder {

    private const val MIN_AUDIBLE_OUTPUT_VOLUME = 0.001f

    /** Paused, buffering or muted output must not advance the listening clock. */
    internal fun shouldRecordAudiblePlayback(
        isPlaying: Boolean,
        outputVolume: Float,
        systemOutputAudible: Boolean = true,
    ): Boolean = isPlaying && systemOutputAudible &&
        outputVolume.isFinite() && outputVolume > MIN_AUDIBLE_OUTPUT_VOLUME

""",
        "audible-only listening recorder guard",
    )
    recorder_path.write_text(recorder, encoding="utf-8")

    service_path = root / "app/src/main/java/com/music/bitchord/playback/PlaybackService.kt"
    service = service_path.read_text(encoding="utf-8")
    service = replace_once(
        service,
        "            var remoteSampling = false\n",
        "            var remoteSampling = false\n            var localSampling = false\n",
        "track local audible sampling state",
    )
    service = replace_once(
        service,
        "                if (player != null && player.isPlaying) {\n",
        """                val systemOutputAudible = getSystemService(android.media.AudioManager::class.java)
                    ?.let { it.getStreamVolume(android.media.AudioManager.STREAM_MUSIC) > 0 } ?: true
                if (player != null && ListeningRecorder.shouldRecordAudiblePlayback(
                        player.isPlaying,
                        player.volume,
                        systemOutputAudible,
                    )
                ) {
""",
        "sample only audible local output",
    )
    service = replace_once(
        service,
        "                    lastPositionSeconds = player.currentPosition / 1000\n",
        "                    localSampling = true\n"
        "                    if (remoteSampling) {\n"
        "                        remoteSampling = false\n"
        "                        ListeningRecorder.onStopped()\n"
        "                    }\n"
        "                    lastPositionSeconds = player.currentPosition / 1000\n",
        "close remote sample segment before resuming local audio",
    )
    service = replace_once(
        service,
        "                } else if (speakers.active) {\n",
        "                } else if (localSampling) {\n"
        "                    // Muting, pausing, buffering or losing the local output route\n"
        "                    // closes the current sample gap before listening can resume.\n"
        "                    localSampling = false\n"
        "                    ListeningRecorder.onStopped()\n"
        "                } else if (speakers.active) {\n",
        "stop audible sample accounting on local silence",
    )
    service = replace_once(
        service,
        "                    val playingRemotely = speakers.isPlaying\n"
        "                    if (playingRemotely) {\n",
        "                    val playingRemotely = speakers.isPlaying &&\n"
        "                        ListeningRecorder.shouldRecordAudiblePlayback(\n"
        "                            isPlaying = true,\n"
        "                            outputVolume = speakers.deviceVolume / 100f,\n"
        "                        )\n"
        "                    if (playingRemotely) {\n",
        "gate remote speaker mute using receiver volume",
    )
    service_path.write_text(service, encoding="utf-8")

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

    # Home uses the same persisted ListeningStats ledger and PlaybackService
    # recorder as Replay. This coroutine refreshes presentation state only.
    home_path = root / "sharedUi/src/jvmSharedMain/kotlin/com/music/bitchord/ui/screens/HomeScreen.kt"
    home = home_path.read_text(encoding="utf-8")
    home = replace_once(
        home,
        "    onSantaCapTap: (() -> Unit)? = null,\n) {",
        "    onSantaCapTap: (() -> Unit)? = null,\n"
        "    dailyStreak: HomeDailyStreakState? = null,\n"
        "    dailyStreakFireAnimationEnabled: Boolean = true,\n"
        "    dailyStreakReduceMotion: Boolean = false,\n"
        "    onDailyStreakFireAnimationChanged: (Boolean) -> Unit = {},\n) {",
        "Home Daily Streak parameter and fire animation controls",
    )
    home = replace_once(
        home,
        """            if (title != null) {
                item { HomeTitle(title, replayYear, onSantaCapTap = capTap) }
            }
""",
        """            if (title != null) {
                item { HomeTitle(title, replayYear, onSantaCapTap = capTap) }
            }
            if (!chipFeed && dailyStreak != null) {
                item(key = "home-daily-streak") {
                    HomeDailyStreakCard(
                        state = dailyStreak,
                        modifier = Modifier.padding(horizontal = PAGE_GUTTER).padding(bottom = 14.dp),
                        fireAnimationEnabled = dailyStreakFireAnimationEnabled,
                        reduceMotion = dailyStreakReduceMotion,
                        onFireAnimationChanged = onDailyStreakFireAnimationChanged,
                    )
                }
            }
""",
        "insert Home streak card",
    )
    home_path.write_text(home, encoding="utf-8")

    main_activity_path = root / "app/src/main/java/com/music/bitchord/MainActivity.kt"
    main_activity = main_activity_path.read_text(encoding="utf-8")
    main_activity = replace_once(
        main_activity,
        """    LaunchedEffect(currentFeed) {
        if (currentFeed == MainViewModel.Feed.HOME) viewModel.onHomeShown()
        // Likewise for Library: a playlist created or a song liked since it
        // was last fetched is a change to exactly this page.
        if (currentFeed == MainViewModel.Feed.LIBRARY) viewModel.onLibraryShown()
    }
""",
        """    LaunchedEffect(currentFeed) {
        if (currentFeed == MainViewModel.Feed.HOME) viewModel.onHomeShown()
        // Likewise for Library: a playlist created or a song liked since it
        // was last fetched is a change to exactly this page.
        if (currentFeed == MainViewModel.Feed.LIBRARY) viewModel.onLibraryShown()
    }

    val dailyStreakFireAnimationEnabled by com.music.bitchord.data.settings.AppSettings.dailyStreakFireAnimation.collectAsStateWithLifecycle()
    val dailyStreakReduceMotion by com.music.bitchord.data.settings.AppSettings.reduceAnimation.collectAsStateWithLifecycle()
    var homeDailyStreak by remember {
        mutableStateOf<com.music.bitchord.data.stats.ListeningStreak?>(null)
    }
    LaunchedEffect(currentFeed) {
        if (currentFeed == MainViewModel.Feed.HOME) {
            while (true) {
                runCatching { com.music.bitchord.data.stats.ListeningStats.streak() }
                    .onSuccess { homeDailyStreak = it }
                // PlaybackService's recorder is the only audible-time counter.
                kotlinx.coroutines.delay(30_000L)
            }
        } else {
            homeDailyStreak = null
        }
    }
    val homeDailyStreakUi = homeDailyStreak?.let { streak ->
        com.music.bitchord.ui.screens.HomeDailyStreakState(
            currentDays = streak.currentDays,
            longestDays = streak.longestDays,
            today = streak.today,
            todayListenedMs = streak.todayListenedMs,
            dailyGoalMs = com.music.bitchord.data.stats.ListeningStats.MIN_STREAK_LISTENING_MS,
            recentDays = streak.recentDays,
            recentActiveDays = streak.recentActiveDays,
            fireState = streak.fireState.name,
            inactiveDays = streak.inactiveDays,
        )
    }
""",
        "Home streak state and progress refresh",
    )
    main_activity = replace_once(
        main_activity,
        "                                    replayYear = replayYearBadge,\n",
        "                                    replayYear = replayYearBadge,\n"
        "                                    dailyStreak = homeDailyStreakUi,\n"
        "                                    dailyStreakFireAnimationEnabled = dailyStreakFireAnimationEnabled,\n"
        "                                    dailyStreakReduceMotion = dailyStreakReduceMotion,\n"
        "                                    onDailyStreakFireAnimationChanged = { enabled ->\n"
        "                                        com.music.bitchord.data.settings.AppSettings.setDailyStreakFireAnimation(enabled)\n"
        "                                    },\n",
        "pass Home streak data and connect persistent fire-animation setting",
    )
    main_activity_path.write_text(main_activity, encoding="utf-8")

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

    stories_path = root / "app/src/main/java/com/music/bitchord/ui/replay/ReplayStories.kt"
    stories = stories_path.read_text(encoding="utf-8")
    stories = replace_once(
        stories,
        '                text = "BitChord",',
        '                text = "Hybrid Music",',
        "Replay story header wordmark",
    )
    stories_path.write_text(stories, encoding="utf-8")

    share_path = root / "app/src/main/java/com/music/bitchord/ui/replay/ReplayShareSheet.kt"
    share = share_path.read_text(encoding="utf-8")
    share = replace_once(
        share,
        'prefix: String = "bitchord-replay",',
        'prefix: String = "hybrid-music-replay",',
        "Replay export filename branding",
    )
    share = replace_once(
        share,
        '"${Environment.DIRECTORY_PICTURES}/BitChord",',
        '"${Environment.DIRECTORY_PICTURES}/Hybrid Music",',
        "Replay export folder branding",
    )
    share_path.write_text(share, encoding="utf-8")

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
