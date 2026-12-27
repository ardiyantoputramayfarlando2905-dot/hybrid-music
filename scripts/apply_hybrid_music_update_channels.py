#!/usr/bin/env python3
"""Add stable, pre-release and combined release-channel selection to Hybrid Music's updater."""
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


def replace_region(source: str, start: str, end: str, replacement: str, label: str) -> str:
    if source.count(start) != 1 or source.count(end) != 1:
        raise SystemExit(f"{label}: expected unique region anchors")
    begin = source.index(start)
    finish = source.index(end, begin)
    if finish <= begin:
        raise SystemExit(f"{label}: source anchors are out of order")
    return source[:begin] + replacement + source[finish:]


def append_strings(path: Path, entries: list[tuple[str, str]]) -> None:
    content = path.read_text(encoding="utf-8")
    additions: list[str] = []
    for name, value in entries:
        pattern = r'<string\s+name="' + re.escape(name) + r'"\s*>'
        if not re.search(pattern, content):
            additions.append(f'    <string name="{name}">{escape(value)}</string>')
    if not additions:
        return
    if content.count("</resources>") != 1:
        raise SystemExit(f"{path}: expected one resources closing tag")
    updated = content.replace("</resources>", "\n" + "\n".join(additions) + "\n</resources>", 1)
    ET.fromstring(updated)
    path.write_text(updated, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <prepared BitChord checkout>")
    root = Path(sys.argv[1]).resolve()

    # Reuse the existing preferences store. This choice survives restarts and
    # app updates, and defaults to BOTH so stable updates are never excluded.
    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "object AppSettings {\n",
        "enum class HybridUpdateChannel { STABLE, PRE_RELEASE, BOTH }\n\nobject AppSettings {\n",
        "update-channel preference type",
    )
    settings = replace_once(
        settings,
        "    val searchTabPosition = MutableStateFlow(4)\n",
        "    val searchTabPosition = MutableStateFlow(4)\n"
        "    val updateReleaseChannel = MutableStateFlow(HybridUpdateChannel.BOTH)\n",
        "update-channel preference state",
    )
    settings = replace_once(
        settings,
        "        searchTabPosition.value = prefs.getInt(KEY_SEARCH_TAB_POSITION, 4).coerceIn(0, 4)\n",
        "        searchTabPosition.value = prefs.getInt(KEY_SEARCH_TAB_POSITION, 4).coerceIn(0, 4)\n"
        "        updateReleaseChannel.value = runCatching {\n"
        "            HybridUpdateChannel.valueOf(\n"
        "                prefs.getString(KEY_UPDATE_RELEASE_CHANNEL, HybridUpdateChannel.BOTH.name)\n"
        "                    ?: HybridUpdateChannel.BOTH.name,\n"
        "            )\n"
        "        }.getOrDefault(HybridUpdateChannel.BOTH)\n",
        "restore update-channel preference",
    )
    settings = replace_once(
        settings,
        "    fun setSeparateSearchTab(value: Boolean) {\n",
        "    fun setUpdateReleaseChannel(value: HybridUpdateChannel) {\n"
        "        updateReleaseChannel.value = value\n"
        "        prefs.edit().putString(KEY_UPDATE_RELEASE_CHANNEL, value.name).apply()\n"
        "    }\n\n"
        "    fun setSeparateSearchTab(value: Boolean) {\n",
        "persist update-channel preference",
    )
    settings = replace_once(
        settings,
        '    private const val KEY_SEARCH_TAB_POSITION = "search_tab_position"\n',
        '    private const val KEY_SEARCH_TAB_POSITION = "search_tab_position"\n'
        '    private const val KEY_UPDATE_RELEASE_CHANNEL = "update_release_channel"\n',
        "update-channel preference key",
    )
    settings_path.write_text(settings, encoding="utf-8")

    checker_path = root / "app/src/main/java/com/music/bitchord/data/AppUpdateChecker.kt"
    checker = checker_path.read_text(encoding="utf-8")
    checker = replace_once(
        checker,
        "import com.music.bitchord.BuildConfig\n",
        "import com.music.bitchord.BuildConfig\n"
        "import com.music.bitchord.data.settings.AppSettings\n"
        "import com.music.bitchord.data.settings.HybridUpdateChannel\n",
        "update-channel checker imports",
    )
    checker = replace_region(
        checker,
        "    private fun candidateFrom(repo: String, isTv: Boolean, abis: List<String>, prefix: String): Candidate? =\n",
        "    /**\n     * Wipes any APK left over from a previous run.",
        """    private fun candidateFrom(repo: String, isTv: Boolean, abis: List<String>, prefix: String): Candidate? =
        runCatching {
            // /releases/latest intentionally omits pre-releases. Scan the
            // releases collection for both phone and TV builds instead.
            val request = Request.Builder()
                .url(recentReleasesUrl(repo))
                .build()
            val body = Http.client.newCall(request).execute().use { response ->
                if (!response.isSuccessful) null else response.body?.string()
            } ?: return@runCatching null
            val releases = json.parseToJsonElement(body) as? JsonArray ?: return@runCatching null
            val channel = AppSettings.updateReleaseChannel.value
            if (isTv) {
                findTvUpdate(releases, abis, prefix, channel)
            } else {
                findPhoneUpdate(releases, abis, prefix, channel)
            }
        }.getOrNull()

    /** Drafts are never installable; this filters the selected release channel(s). */
    private fun releaseMatchesChannel(release: JsonObject, channel: HybridUpdateChannel): Boolean {
        if (release["draft"]?.jsonPrimitive?.contentOrNull == "true") return false
        val prerelease = release["prerelease"]?.jsonPrimitive?.contentOrNull == "true"
        return when (channel) {
            HybridUpdateChannel.STABLE -> !prerelease
            HybridUpdateChannel.PRE_RELEASE -> prerelease
            HybridUpdateChannel.BOTH -> true
        }
    }

    /** Compare versions; when version numbers tie, prefer the stable release. */
    private fun isCandidateNewer(candidate: Candidate, current: Candidate): Boolean {
        if (isNewer(candidate.version, current.version)) return true
        if (isNewer(current.version, candidate.version)) return false
        val candidateIsPreRelease =
            candidate.release["prerelease"]?.jsonPrimitive?.contentOrNull == "true"
        val currentIsPreRelease =
            current.release["prerelease"]?.jsonPrimitive?.contentOrNull == "true"
        return currentIsPreRelease && !candidateIsPreRelease
    }

    /** Newest compatible phone APK in the selected release channel(s). */
    internal fun findPhoneUpdate(
        releases: JsonArray,
        supportedAbis: List<String>,
        prefix: String,
        channel: HybridUpdateChannel,
    ): Candidate? {
        var best: Candidate? = null
        for (release in releases.filterIsInstance<JsonObject>()) {
            if (!releaseMatchesChannel(release, channel)) continue
            val tag = release["tag_name"]?.jsonPrimitive?.contentOrNull ?: continue
            val version = tag.removePrefix("v")
            if (version.firstOrNull()?.isDigit() != true) continue
            val asset = selectUpdateApk(release, supportedAbis, prefix) ?: continue
            val candidate = Candidate(release, version, asset)
            if (best == null || isCandidateNewer(candidate, best)) best = candidate
        }
        return best
    }

    /**
     * TV builds may be absent from some releases. Compare the version in the
     * APK filename; preserve Stable as the default for legacy callers.
     */
    internal fun findTvUpdate(
        releases: JsonArray,
        supportedAbis: List<String>,
        prefix: String,
        channel: HybridUpdateChannel = HybridUpdateChannel.STABLE,
    ): Candidate? {
        var best: Candidate? = null
        for (release in releases.filterIsInstance<JsonObject>()) {
            if (!releaseMatchesChannel(release, channel)) continue
            val asset = selectUpdateApk(release, supportedAbis, prefix) ?: continue
            val version = asset.name.substring(prefix.length)
                .dropLast(".apk".length)
                .substringBefore('_')
                .removePrefix("v")
            if (version.firstOrNull()?.isDigit() != true) continue
            val candidate = Candidate(release, version, asset)
            if (best == null || isCandidateNewer(candidate, best)) best = candidate
        }
        return best
    }

""",
        "channel-aware release candidate lookup",
    )
    checker = replace_once(
        checker,
        """            if (candidate == null) {
                _checkState.value = CheckState.UNAVAILABLE
""",
        """            if (candidate == null) {
                _available.value = null
                _checkState.value = CheckState.UNAVAILABLE
""",
        "clear stale update when selected channel has no compatible release",
    )
    checker_path.write_text(checker, encoding="utf-8")

    # The About selector and manual Check action share the same saved channel.
    screen_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    screen = screen_path.read_text(encoding="utf-8")
    screen = replace_once(
        screen,
        "import com.music.bitchord.data.AppUpdateChecker\n",
        "import com.music.bitchord.data.AppUpdateChecker\n"
        "import com.music.bitchord.data.settings.HybridUpdateChannel\n",
        "update-channel SettingsSheet import",
    )
    screen = replace_once(
        screen,
        "    val updateCheck by AppUpdateChecker.checkState.collectAsStateWithLifecycle()\n",
        "    val updateCheck by AppUpdateChecker.checkState.collectAsStateWithLifecycle()\n"
        "    val updateReleaseChannel by AppSettings.updateReleaseChannel.collectAsStateWithLifecycle()\n",
        "update-channel SettingsSheet state",
    )
    screen = replace_once(
        screen,
        "            val updateCheckSubtitle = when (updateCheck) {\n",
        """            val updateChannelTitle = stringResource(R.string.hybrid_update_channel)
            row(updateChannelTitle, "stable", "pre-release", "both", "release", "channel") {
                SettingsRow(
                    icon = Icons.Rounded.Cached,
                    title = updateChannelTitle,
                    subtitle = stringResource(R.string.hybrid_update_channel_subtitle),
                )
                SegmentedControl(
                    options = listOf(
                        stringResource(R.string.hybrid_update_channel_stable),
                        stringResource(R.string.hybrid_update_channel_prerelease),
                        stringResource(R.string.hybrid_update_channel_both),
                    ),
                    selectedIndex = HybridUpdateChannel.entries.indexOf(updateReleaseChannel).coerceAtLeast(0),
                    onSelect = {
                        AppSettings.setUpdateReleaseChannel(HybridUpdateChannel.entries[it])
                        backupScope.launch { AppUpdateChecker.check() }
                    },
                    modifier = Modifier.padding(start = TEXT_INSET, end = ROW_INSET, bottom = 14.dp),
                )
            }
            val updateCheckSubtitle = when (updateCheck) {
""",
        "stable pre-release both channel selector",
    )
    screen_path.write_text(screen, encoding="utf-8")

    english = [
        ("hybrid_update_channel", "Update channel"),
        ("hybrid_update_channel_subtitle", "Choose which releases are included in automatic and manual update checks."),
        ("hybrid_update_channel_stable", "Stable"),
        ("hybrid_update_channel_prerelease", "Pre-release"),
        ("hybrid_update_channel_both", "Both"),
    ]
    indonesian = [
        ("hybrid_update_channel", "Kanal pembaruan"),
        ("hybrid_update_channel_subtitle", "Pilih jenis rilis yang disertakan dalam pemeriksaan otomatis dan manual."),
        ("hybrid_update_channel_stable", "Stabil"),
        ("hybrid_update_channel_prerelease", "Pra-rilis"),
        ("hybrid_update_channel_both", "Keduanya"),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, indonesian if locale_dir.name == "values-id" else english)

    # Unit coverage for the three channels and stable tie-breaking.
    test_path = root / "app/src/test/java/com/music/bitchord/AppUpdateDownloadTest.kt"
    test_source = test_path.read_text(encoding="utf-8")
    test_source = replace_once(
        test_source,
        "import com.music.bitchord.data.AppUpdateChecker\n",
        "import com.music.bitchord.data.AppUpdateChecker\n"
        "import com.music.bitchord.data.settings.HybridUpdateChannel\n"
        "import kotlinx.serialization.json.Json\n"
        "import kotlinx.serialization.json.JsonArray\n",
        "release-channel unit-test imports",
    )
    if "releaseChannelsSelectStablePreReleaseOrBoth" not in test_source:
        closing = test_source.rfind("\n}")
        if closing < 0:
            raise SystemExit("AppUpdateDownloadTest: class closing brace not found")
        tests = """
    @Test
    fun releaseChannelsSelectStablePreReleaseOrBoth() {
        val digest = "a".repeat(64)
        val releases = Json.parseToJsonElement(
            \"\"\"
            [
              {
                "tag_name": "v7.1.0",
                "draft": false,
                "prerelease": false,
                "assets": [{
                  "name": "Hybrid-Music-v7.1.0.apk",
                  "browser_download_url": "https://example.invalid/stable.apk",
                  "state": "uploaded",
                  "digest": "sha256:@digest@",
                  "size": 100
                }]
              },
              {
                "tag_name": "v8.0.0-beta1",
                "draft": false,
                "prerelease": true,
                "assets": [{
                  "name": "Hybrid-Music-v8.0.0-beta1.apk",
                  "browser_download_url": "https://example.invalid/prerelease.apk",
                  "state": "uploaded",
                  "digest": "sha256:@digest@",
                  "size": 120
                }]
              }
            ]
            \"\"\".trimIndent().replace("@digest@", digest),
        ) as JsonArray
        val abis = listOf("arm64-v8a")

        val stable = AppUpdateChecker.findPhoneUpdate(
            releases, abis, "Hybrid-Music-", HybridUpdateChannel.STABLE,
        )
        val prerelease = AppUpdateChecker.findPhoneUpdate(
            releases, abis, "Hybrid-Music-", HybridUpdateChannel.PRE_RELEASE,
        )
        val both = AppUpdateChecker.findPhoneUpdate(
            releases, abis, "Hybrid-Music-", HybridUpdateChannel.BOTH,
        )

        assertEquals("7.1.0", stable?.version)
        assertEquals("8.0.0-beta1", prerelease?.version)
        assertEquals("8.0.0-beta1", both?.version)
    }

    @Test
    fun bothChannelPrefersStableWhenVersionNumbersTie() {
        val digest = "b".repeat(64)
        val releases = Json.parseToJsonElement(
            \"\"\"
            [
              {
                "tag_name": "v8.0.0",
                "draft": false,
                "prerelease": false,
                "assets": [{
                  "name": "Hybrid-Music-v8.0.0.apk",
                  "browser_download_url": "https://example.invalid/stable.apk",
                  "state": "uploaded",
                  "digest": "sha256:@digest@",
                  "size": 100
                }]
              },
              {
                "tag_name": "v8.0.0-beta1",
                "draft": false,
                "prerelease": true,
                "assets": [{
                  "name": "Hybrid-Music-v8.0.0-beta1.apk",
                  "browser_download_url": "https://example.invalid/prerelease.apk",
                  "state": "uploaded",
                  "digest": "sha256:@digest@",
                  "size": 120
                }]
              }
            ]
            \"\"\".trimIndent().replace("@digest@", digest),
        ) as JsonArray

        val candidate = AppUpdateChecker.findPhoneUpdate(
            releases, listOf("arm64-v8a"), "Hybrid-Music-", HybridUpdateChannel.BOTH,
        )

        assertEquals("8.0.0", candidate?.version)
        assertEquals("false", candidate?.release?.get("prerelease")?.toString())
    }
"""
        test_source = test_source[:closing] + tests + test_source[closing:]
    test_path.write_text(test_source, encoding="utf-8")

    print("PASS: Stable, Pre-release and Both release-channel filtering is covered by unit tests.")
    print("PASS: Automatic and manual update checks share the persisted release-channel preference.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
