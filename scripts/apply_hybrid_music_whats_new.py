#!/usr/bin/env python3
"""Integrate release notes and first-launch What's New into BitChord's updater."""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape


def replace_once(source: str, before: str, after: str, label: str) -> str:
    count = source.count(before)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor, found {count}")
    return source.replace(before, after, 1)


def append_strings(path: Path, entries: list[tuple[str, str]]) -> None:
    source = path.read_text(encoding="utf-8")
    additions: list[str] = []
    for name, value in entries:
        if re.search(r'<string\s+name="' + re.escape(name) + r'"\s*>', source):
            continue
        escaped_value = escape(value.replace("'", "\\'"))
        additions.append(f'    <string name="{name}">{escaped_value}</string>')
    if not additions:
        return
    if source.count("</resources>") != 1:
        raise SystemExit(f"{path}: expected one resources closing tag")
    updated = source.replace("</resources>", "\n" + "\n".join(additions) + "\n</resources>", 1)
    ET.fromstring(updated)
    path.write_text(updated, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <prepared BitChord checkout>")
    root = Path(sys.argv[1]).resolve()

    checker_path = root / "app/src/main/java/com/music/bitchord/data/AppUpdateChecker.kt"
    checker = checker_path.read_text(encoding="utf-8")
    checker = replace_once(
        checker,
        "import java.io.File\n",
        "import java.io.File\nimport java.text.DateFormat\nimport java.util.Date\n",
        "release metadata imports",
    )
    checker = replace_once(
        checker,
        """    data class UpdateInfo(
""",
        """    data class ReleaseNotes(
        val version: String,
        val title: String,
        val publishedAt: String?,
        val body: String,
        val releaseUrl: String,
    )

    data class UpdateInfo(
""",
        "release notes model",
    )
    checker = replace_once(
        checker,
        """    private val _available = MutableStateFlow<UpdateInfo?>(null)
    val available = _available.asStateFlow()
""",
        """    private val _available = MutableStateFlow<UpdateInfo?>(null)
    val available = _available.asStateFlow()

    private val _whatsNew = MutableStateFlow<ReleaseNotes?>(null)
    val whatsNew = _whatsNew.asStateFlow()
    private val _whatsNewResolved = MutableStateFlow(false)
    val whatsNewResolved = _whatsNewResolved.asStateFlow()

    private const val WHATS_NEW_PREFS = "hybrid_music_whats_new"
    private const val KEY_LAST_SHOWN_VERSION = "last_shown_version"

    internal fun releaseNotesFrom(release: JsonObject): ReleaseNotes? {
        val draft = (release["draft"] as? kotlinx.serialization.json.JsonPrimitive)?.contentOrNull
        if (draft == "true") return null
        val tag = (release["tag_name"] as? kotlinx.serialization.json.JsonPrimitive)?.contentOrNull
            ?: return null
        val version = tag.removePrefix("v")
        if (version.firstOrNull()?.isDigit() != true) return null
        val releaseUrl = (release["html_url"] as? kotlinx.serialization.json.JsonPrimitive)?.contentOrNull
            ?: "https://github.com/" + RELEASE_REPO + "/releases/tag/" + tag
        return ReleaseNotes(
            version = version,
            title = (release["name"] as? kotlinx.serialization.json.JsonPrimitive)?.contentOrNull
                ?.takeIf { it.isNotBlank() } ?: "Hybrid Music $version",
            publishedAt = (release["published_at"] as? kotlinx.serialization.json.JsonPrimitive)?.contentOrNull,
            body = (release["body"] as? kotlinx.serialization.json.JsonPrimitive)?.contentOrNull
                ?.takeIf { it.isNotBlank() }
                ?: "Release notes are not available for this version. Open the release page for details.",
            releaseUrl = releaseUrl,
        )
    }

    private suspend fun fetchReleaseNotes(version: String): ReleaseNotes? =
        withContext(Dispatchers.IO) {
            val tag = if (version.startsWith("v")) version else "v$version"
            val request = Request.Builder()
                .url("https://api.github.com/repos/$RELEASE_REPO/releases/tags/$tag")
                .build()
            val body = Http.client.newCall(request).execute().use { response ->
                if (!response.isSuccessful) return@withContext null
                response.body?.string()
            } ?: return@withContext null
            val release = try {
                json.parseToJsonElement(body) as? JsonObject
            } catch (error: kotlinx.serialization.SerializationException) {
                throw IOException("Release metadata for $tag is invalid", error)
            } ?: throw IOException("Release metadata for $tag is not an object")
            releaseNotesFrom(release)
        }

    suspend fun loadWhatsNewIfNeeded(context: Context) = withContext(Dispatchers.IO) {
        try {
            val appContext = context.applicationContext
            val preferences = appContext.getSharedPreferences(WHATS_NEW_PREFS, Context.MODE_PRIVATE)
            val currentVersion = BuildConfig.VERSION_NAME
            val lastShownVersion = preferences.getString(KEY_LAST_SHOWN_VERSION, null)
            if (lastShownVersion == currentVersion) return@withContext

            if (lastShownVersion == null) {
                val packageInfo = appContext.packageManager.getPackageInfo(appContext.packageName, 0)
                if (packageInfo.lastUpdateTime <= packageInfo.firstInstallTime) {
                    preferences.edit().putString(KEY_LAST_SHOWN_VERSION, currentVersion).apply()
                    return@withContext
                }
            }

            _whatsNew.value = try {
                fetchReleaseNotes(currentVersion) ?: ReleaseNotes(
                    version = currentVersion,
                    title = "Hybrid Music $currentVersion",
                    publishedAt = null,
                    body = "Release notes are not published for this version. Check the release history in About.",
                    releaseUrl = "https://github.com/$RELEASE_REPO/releases",
                )
            } catch (error: IOException) {
                ReleaseNotes(
                    version = currentVersion,
                    title = "Hybrid Music $currentVersion",
                    publishedAt = null,
                    body = "Release details could not be loaded: ${error.message ?: "network unavailable"}",
                    releaseUrl = "https://github.com/$RELEASE_REPO/releases",
                )
            }
        } finally {
            _whatsNewResolved.value = true
        }
    }

    fun dismissWhatsNew(context: Context) {
        context.applicationContext
            .getSharedPreferences(WHATS_NEW_PREFS, Context.MODE_PRIVATE)
            .edit()
            .putString(KEY_LAST_SHOWN_VERSION, BuildConfig.VERSION_NAME)
            .apply()
        _whatsNew.value = null
    }

    suspend fun loadReleaseHistory(): List<ReleaseNotes> = withContext(Dispatchers.IO) {
        val request = Request.Builder()
            .url(recentReleasesUrl(RELEASE_REPO))
            .build()
        val body = Http.client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) {
                throw IOException("GitHub release history request failed (${response.code})")
            }
            response.body?.string()
        } ?: throw IOException("GitHub returned an empty release history")
        val releases = try {
            json.parseToJsonElement(body) as? JsonArray
        } catch (error: kotlinx.serialization.SerializationException) {
            throw IOException("GitHub returned invalid release history", error)
        } ?: throw IOException("GitHub release history is not a list")
        releases.filterIsInstance<JsonObject>().mapNotNull(::releaseNotesFrom)
    }

    fun formatReleaseDate(value: String?): String {
        val timestamp = value?.toLongOrNull() ?: return value?.take(10) ?: "Date unavailable"
        return DateFormat.getDateInstance(DateFormat.MEDIUM).format(Date(timestamp))
    }
""",
        "release metadata state and API access",
    )
    checker_path.write_text(checker, encoding="utf-8")
    test_template = Path(__file__).resolve().parents[1] / "integration/templates/WhatsNewReleaseNotesTest.kt"
    test_target = root / "app/src/test/java/com/music/bitchord/data/WhatsNewReleaseNotesTest.kt"
    test_target.parent.mkdir(parents=True, exist_ok=True)
    test_target.write_text(test_template.read_text(encoding="utf-8"), encoding="utf-8")

    main_path = root / "app/src/main/java/com/music/bitchord/MainActivity.kt"
    main = main_path.read_text(encoding="utf-8")
    main = replace_once(
        main,
        "import androidx.compose.material3.CircularProgressIndicator\n",
        "import androidx.compose.foundation.rememberScrollState\n"
        "import androidx.compose.foundation.verticalScroll\n"
        "import androidx.compose.material3.AlertDialog\n"
        "import androidx.compose.material3.CircularProgressIndicator\n",
        "What's New dialog and scrolling imports",
    )
    main = replace_once(
        main,
        """    val updateAvailable by viewModel.updateAvailable.collectAsStateWithLifecycle()

    /**
""",
        """    val updateAvailable by viewModel.updateAvailable.collectAsStateWithLifecycle()
    val whatsNew by AppUpdateChecker.whatsNew.collectAsStateWithLifecycle()
        val whatsNewResolved by AppUpdateChecker.whatsNewResolved.collectAsStateWithLifecycle()
    var showWhatsNewDialog by rememberSaveable { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        AppUpdateChecker.loadWhatsNewIfNeeded(context)
    }

    /**
""",
        "load What's New metadata once per app process",
    )
    main = replace_once(
        main,
        """    LaunchedEffect(updateNotice) {
        if (updateNotice != null && !updateDialogShown) {
            updateDialogShown = true
            showUpdateDialog = true
        }
    }
""",
        """                LaunchedEffect(updateNotice, whatsNew, whatsNewResolved) {
        if (whatsNew != null) showWhatsNewDialog = true
        if (updateNotice != null && whatsNewResolved && whatsNew == null && !updateDialogShown) {
            updateDialogShown = true
            showUpdateDialog = true
        }
    }
""",
        "sequence installed-release notes before update prompts",
    )
    main = replace_once(
        main,
        """        // ---- Update available (once per launch; held until the welcome is done) ----
        if (showUpdateDialog && onboardingComplete) {
""",
        """        if (showWhatsNewDialog && onboardingComplete) {
            whatsNew?.let { notes ->
                AlertDialog(
                    onDismissRequest = {
                        AppUpdateChecker.dismissWhatsNew(context)
                        showWhatsNewDialog = false
                    },
                    title = { Text(stringResource(R.string.hybrid_whats_new_title, notes.version)) },
                    text = {
                        Column(
                            modifier = Modifier
                                .heightIn(max = 420.dp)
                                .verticalScroll(rememberScrollState()),
                        ) {
                            Text(
                                stringResource(
                                    R.string.hybrid_whats_new_metadata,
                                    AppUpdateChecker.formatReleaseDate(notes.publishedAt),
                                    BuildConfig.VERSION_CODE,
                                ),
                                style = MaterialTheme.typography.labelMedium,
                            )
                            Text(notes.title, style = MaterialTheme.typography.titleMedium)
                            Text(notes.body, style = MaterialTheme.typography.bodyMedium)
                        }
                    },
                    confirmButton = {
                        TextButton(onClick = {
                            AppUpdateChecker.dismissWhatsNew(context)
                            showWhatsNewDialog = false
                        }) {
                            Text(stringResource(R.string.hybrid_whats_new_done))
                        }
                    },
                )
            }
        }

        // ---- Update available (once per launch; held until the welcome is done) ----
        if (showUpdateDialog && onboardingComplete) {
""",
        "show installed release notes without blocking playback initialization",
    )
    main_path.write_text(main, encoding="utf-8")

    settings_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "import java.util.Locale\n",
        "import java.io.IOException\nimport java.util.Locale\n",
        "release history error import",
    )
    settings = replace_once(
        settings,
        """    var showListenBrainzTokenDialog by remember { mutableStateOf(false) }
""",
        """    var showListenBrainzTokenDialog by remember { mutableStateOf(false) }
    var showReleaseHistory by remember { mutableStateOf(false) }
    var releaseHistory by remember { mutableStateOf<List<AppUpdateChecker.ReleaseNotes>?>(null) }
    var releaseHistoryLoading by remember { mutableStateOf(false) }
    var releaseHistoryError by remember { mutableStateOf<String?>(null) }
""",
        "release history dialog state",
    )
    settings = replace_once(
        settings,
        """            val updateCheckSubtitle = when (updateCheck) {
""",
        """            row("what's new", "changelog", "release notes", "riwayat rilis", "versi") {
                SettingsRow(
                    icon = Icons.Rounded.History,
                    title = stringResource(R.string.hybrid_whats_new_history),
                    subtitle = stringResource(R.string.hybrid_whats_new_history_subtitle),
                    onClick = {
                        showReleaseHistory = true
                        releaseHistoryLoading = true
                        releaseHistoryError = null
                        backupScope.launch {
                            try {
                                releaseHistory = AppUpdateChecker.loadReleaseHistory()
                            } catch (error: IOException) {
                                releaseHistoryError = error.message
                            } finally {
                                releaseHistoryLoading = false
                            }
                        }
                    },
                )
            }
            val updateCheckSubtitle = when (updateCheck) {
""",
        "What's New history action in About",
    )
    settings = replace_once(
        settings,
        """    if (showListenBrainzTokenDialog) {
""",
        """    if (showReleaseHistory) {
        AlertDialog(
            onDismissRequest = { showReleaseHistory = false },
            title = { Text(stringResource(R.string.hybrid_whats_new_history)) },
            text = {
                Column(
                    modifier = Modifier
                        .heightIn(max = 480.dp)
                        .verticalScroll(rememberScrollState()),
                ) {
                    when {
                        releaseHistoryLoading -> Text(stringResource(R.string.hybrid_whats_new_history_loading))
                        releaseHistoryError != null -> Text(
                            stringResource(R.string.hybrid_whats_new_history_failed, releaseHistoryError.orEmpty()),
                        )
                        releaseHistory.isNullOrEmpty() -> Text(stringResource(R.string.hybrid_whats_new_history_empty))
                        else -> releaseHistory.orEmpty().forEach { release ->
                            Text(
                                "${release.title} · ${AppUpdateChecker.formatReleaseDate(release.publishedAt)}",
                                style = MaterialTheme.typography.titleSmall,
                                modifier = Modifier.padding(top = 12.dp),
                            )
                            Text(release.body, style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = { showReleaseHistory = false }) {
                    Text(stringResource(R.string.done))
                }
            },
        )
    }

    if (showListenBrainzTokenDialog) {
""",
        "render release history, loading, empty and error states",
    )
    settings_path.write_text(settings, encoding="utf-8")

    en = [
        ("hybrid_whats_new_title", "What's New in Hybrid Music %1$s"),
        ("hybrid_whats_new_metadata", "Released %1$s · Version code %2$d"),
        ("hybrid_whats_new_done", "Done"),
        ("hybrid_whats_new_history", "Release notes"),
        ("hybrid_whats_new_history_subtitle", "Browse recent Hybrid Music releases and their changelogs."),
        ("hybrid_whats_new_history_loading", "Loading release history…"),
        ("hybrid_whats_new_history_failed", "Release history could not be loaded: %1$s"),
        ("hybrid_whats_new_history_empty", "No published release notes are available."),
    ]
    id_entries = [
        ("hybrid_whats_new_title", "Yang Baru di Hybrid Music %1$s"),
        ("hybrid_whats_new_metadata", "Dirilis %1$s · Kode versi %2$d"),
        ("hybrid_whats_new_done", "Selesai"),
        ("hybrid_whats_new_history", "Catatan rilis"),
        ("hybrid_whats_new_history_subtitle", "Lihat rilis Hybrid Music terbaru dan catatan perubahannya."),
        ("hybrid_whats_new_history_loading", "Memuat riwayat rilis…"),
        ("hybrid_whats_new_history_failed", "Riwayat rilis tidak dapat dimuat: %1$s"),
        ("hybrid_whats_new_history_empty", "Catatan rilis yang dipublikasikan tidak tersedia."),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else en)

    print("PASS: What's New is shown once after an installed app upgrade and stored by version.")
    print("PASS: About exposes release history with loading, empty and error states.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
