#!/usr/bin/env python3
"""Apply Hybrid Music release-feed and safe APK-install patches to pinned BitChord."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RELEASE_REPO = "ardiyantoputramayfarlando2905-dot/hybrid-music"


def replace_once(source: str, before: str, after: str, label: str) -> str:
    count = source.count(before)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor, found {count}")
    return source.replace(before, after, 1)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <prepared BitChord checkout>")
    root = Path(sys.argv[1]).resolve()
    updater = root / "app/src/main/java/com/music/bitchord/data/AppUpdateChecker.kt"
    if not updater.is_file():
        raise SystemExit(f"BitChord updater source is missing: {updater}")

    source = updater.read_text(encoding="utf-8")
    source = replace_once(
        source,
        'private const val RELEASE_REPO = "TeamBitChord/BitChord"',
        f'private const val RELEASE_REPO = "{RELEASE_REPO}"',
        "Hybrid Music GitHub Releases source",
    )
    source = replace_once(
        source,
        "        data class Ready(val file: File) : DownloadState\n        data class Failed(val message: String) : DownloadState\n",
        "        data class Ready(val file: File) : DownloadState\n"
        "        data object Installing : DownloadState\n"
        "        data object Installed : DownloadState\n"
        "        data class Failed(val message: String) : DownloadState\n",
        "observable package installation states",
    )
    source = replace_once(
        source,
        "    private val _download = MutableStateFlow<DownloadState>(DownloadState.Idle)\n"
        "    val download = _download.asStateFlow()\n",
        "    private val _download = MutableStateFlow<DownloadState>(DownloadState.Idle)\n"
        "    val download = _download.asStateFlow()\n\n"
        "    internal fun onInstallStatus(status: Int, message: String?) {\n"
        "        _download.value = when (status) {\n"
        "            android.content.pm.PackageInstaller.STATUS_PENDING_USER_ACTION -> DownloadState.Installing\n"
        "            android.content.pm.PackageInstaller.STATUS_SUCCESS -> DownloadState.Installed\n"
        "            else -> DownloadState.Failed(\n"
        "                message?.takeIf { it.isNotBlank() }\n"
        "                    ?: \"Android Package Installer failed (status $status)\",\n"
        "            )\n"
        "        }\n"
        "    }\n",
        "surface the final Android installer result",
    )
    source = replace_once(
        source,
        "if (downloadJob?.isActive == true || _download.value is DownloadState.Ready) return@withContext",
        "if (downloadJob?.isActive == true || _download.value is DownloadState.Ready ||\n"
        "            _download.value is DownloadState.Installing\n"
        "        ) return@withContext",
        "retain installer assets while PackageInstaller is active",
    )
    source = replace_once(
        source,
        "        if (downloadJob?.isActive == true) return\n",
        "        if (downloadJob?.isActive == true || _download.value is DownloadState.Ready ||\n"
        "            _download.value is DownloadState.Installing\n"
        "        ) return\n",
        "prevent duplicate download or install jobs",
    )
    source = replace_once(
        source,
        """    internal fun verifyDownload(expectedSize: Long?, expectedSha256: String?, file: File): String? {
        if (expectedSize != null && file.length() != expectedSize) {
""",
        """    internal fun verifyDownload(expectedSize: Long?, expectedSha256: String?, file: File): String? {
        if (expectedSha256.isNullOrBlank()) {
            return "Release asset does not publish a SHA-256 checksum"
        }
        if (expectedSize != null && file.length() != expectedSize) {
""",
        "mandatory GitHub asset checksum verification",
    )
    source = replace_once(
        source,
        "    internal fun verifyDownload(expectedSize: Long?, expectedSha256: String?, file: File): String? {\n",
        """    internal fun isValidSha256(value: String?): Boolean =
        value?.matches(Regex("^[0-9a-fA-F]{64}$")) == true

    internal fun isSecureAssetUrl(value: String?): Boolean {
        val uri = value?.let { runCatching { java.net.URI(it) }.getOrNull() } ?: return false
        return uri.scheme.equals("https", ignoreCase = true) &&
            !uri.host.isNullOrBlank() && uri.userInfo == null
    }

    internal fun verifyDownload(expectedSize: Long?, expectedSha256: String?, file: File): String? {
""",
        "strict checksum and HTTPS asset validators",
    )
    source = replace_once(
        source,
        """        if (expectedSha256.isNullOrBlank()) {
            return "Release asset does not publish a SHA-256 checksum"
        }
""",
        """        if (!isValidSha256(expectedSha256)) {
            return "Release asset does not publish a valid SHA-256 checksum"
        }
        if (!file.isFile || file.length() <= 0L) return "Downloaded APK is empty"
""",
        "reject missing or malformed SHA-256 values and empty APKs",
    )
    source = replace_once(
        source,
        """                val digest = asset["digest"]?.jsonPrimitive?.contentOrNull
                    ?.removePrefix("sha256:")
                    ?.takeIf { it.length == 64 }
                val size = asset["size"]?.jsonPrimitive?.contentOrNull?.toLongOrNull()
                UpdateAsset(name, url, digest, size)
""",
        """                val digest = asset["digest"]?.jsonPrimitive?.contentOrNull
                    ?.removePrefix("sha256:")
                    ?.takeIf(::isValidSha256)
                val size = asset["size"]?.jsonPrimitive?.contentOrNull?.toLongOrNull()
                if (digest == null || size == null || size <= 0L || !isSecureAssetUrl(url)) {
                    return@mapNotNull null
                }
                UpdateAsset(name, url, digest, size)
""",
        "only offer downloadable APK assets with valid SHA-256, size and HTTPS",
    )
    source = replace_once(
        source,
        """     * Checks a finished download against the size and SHA-256 GitHub published
     * for the asset. Returns what is wrong with it, or null if it is fine (or
     * the release published nothing to check against).
""",
        """     * Checks a finished download against the release size and required SHA-256.
     * Returns a validation failure, or null only when both checks pass.
""",
        "required checksum contract documentation",
    )

    old_archive_check = """        val archive = runCatching { context.packageManager.getPackageArchiveInfo(file.absolutePath, 0) }.getOrNull()
        if (!isExpectedPackage(archive?.packageName, context.packageName)) {
            file.delete()
            _download.value = DownloadState.Failed("Downloaded APK is not __CTX_PACKAGE__")
            return
        }
        val uri = FileProvider.getUriForFile(context, "__CTX_PACKAGE__.fileprovider", file)
        context.startActivity(
            Intent(Intent.ACTION_INSTALL_PACKAGE)
                .setDataAndType(uri, "application/vnd.android.package-archive")
                .putExtra(Intent.EXTRA_NOT_UNKNOWN_SOURCE, true)
                .putExtra(Intent.EXTRA_RETURN_RESULT, true)
                .addFlags(
                    Intent.FLAG_GRANT_READ_URI_PERMISSION or
                        Intent.FLAG_ACTIVITY_NEW_TASK,
                ),
        )
"""
    old_archive_check = old_archive_check.replace("__CTX_PACKAGE__", chr(36) + "{context.packageName}")
    new_archive_check = """        val compatibilityFailure = verifyArchiveCompatibility(context, file)
        if (compatibilityFailure != null) {
            file.delete()
            _download.value = DownloadState.Failed(compatibilityFailure)
            return
        }

        // Keep the APK until PackageInstaller confirms a successful installation.
        val installer = context.packageManager.packageInstaller
        var sessionId = -1
        try {
            val params = android.content.pm.PackageInstaller.SessionParams(
                android.content.pm.PackageInstaller.SessionParams.MODE_FULL_INSTALL,
            )
            params.setAppPackageName(context.packageName)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                params.setPackageSource(android.content.pm.PackageInstaller.PACKAGE_SOURCE_DOWNLOADED_FILE)
            }
            sessionId = installer.createSession(params)
            installer.openSession(sessionId).use { session ->
                file.inputStream().use { input ->
                    session.openWrite("base.apk", 0, file.length()).use { output ->
                        input.copyTo(output, 64 * 1024)
                        session.fsync(output)
                    }
                }
                val statusIntent = Intent(context, HybridMusicInstallReceiver::class.java)
                    .setAction(HybridMusicInstallReceiver.ACTION_INSTALL_STATUS)
                    .putExtra(HybridMusicInstallReceiver.EXTRA_APK_PATH, file.absolutePath)
                val pendingFlags = android.app.PendingIntent.FLAG_UPDATE_CURRENT or
                    (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                        android.app.PendingIntent.FLAG_MUTABLE
                    } else {
                        0
                    })
                val statusPendingIntent = android.app.PendingIntent.getBroadcast(
                    context, sessionId, statusIntent, pendingFlags,
                )
                _download.value = DownloadState.Installing
                session.commit(statusPendingIntent.intentSender)
            }
        } catch (error: Exception) {
            if (sessionId >= 0) runCatching { installer.abandonSession(sessionId) }
            _download.value = DownloadState.Failed(
                error.message ?: "Android Package Installer could not start",
            )
        }
"""
    source = replace_once(
        source,
        old_archive_check,
        new_archive_check,
        "PackageInstaller session installation and completion callback",
    )

    signer_anchor = """    /** Whether a downloaded APK's package is the one installed; an unreadable archive is not. */
    internal fun isExpectedPackage(archivePackage: String?, ownPackage: String): Boolean =
        archivePackage != null && archivePackage == ownPackage
"""
    signer_helpers = """    /** Compare APK signing certificates before handing an update to Android. */
    internal fun areSignerDigestsCompatible(installed: Set<String>, candidate: Set<String>): Boolean =
        installed.isNotEmpty() && installed == candidate

    /** An update must advance versionCode; version-name sorting alone is insufficient. */
    internal fun isNewerVersionCode(installed: Long, candidate: Long): Boolean =
        candidate > installed

    private fun signerDigests(signatures: Array<android.content.pm.Signature>?): Set<String> =
        signatures.orEmpty().map { signature ->
            MessageDigest.getInstance("SHA-256").digest(signature.toByteArray())
                .joinToString("") { "%02x".format(java.util.Locale.ROOT, it) }
        }.toSet()

    private fun verifyArchiveCompatibility(context: Context, file: File): String? {
        val packageManager = context.packageManager
        val flags = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            android.content.pm.PackageManager.GET_SIGNING_CERTIFICATES
        } else {
            @Suppress("DEPRECATION")
            android.content.pm.PackageManager.GET_SIGNATURES
        }
        val archive = packageManager.getPackageArchiveInfo(file.absolutePath, flags)
            ?: return "Downloaded APK could not be inspected"
        if (!isExpectedPackage(archive.packageName, context.packageName)) {
            return "Downloaded APK package identity does not match this installation"
        }
        val installed = runCatching {
            packageManager.getPackageInfo(context.packageName, flags)
        }.getOrNull() ?: return "Installed Hybrid Music package could not be inspected"

        val archiveVersion = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            archive.longVersionCode
        } else {
            @Suppress("DEPRECATION")
            archive.versionCode.toLong()
        }
        val installedVersion = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            installed.longVersionCode
        } else {
            @Suppress("DEPRECATION")
            installed.versionCode.toLong()
        }
        if (!isNewerVersionCode(installedVersion, archiveVersion)) {
            return "Downloaded APK is not newer than the installed version"
        }

        val archiveSignatures = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            archive.signingInfo?.apkContentsSigners
        } else {
            @Suppress("DEPRECATION")
            archive.signatures
        }
        val installedSignatures = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            installed.signingInfo?.apkContentsSigners
        } else {
            @Suppress("DEPRECATION")
            installed.signatures
        }
        if (!areSignerDigestsCompatible(signerDigests(installedSignatures), signerDigests(archiveSignatures))) {
            return "Downloaded APK signing certificate does not match the installed app"
        }
        return null
    }

""" + signer_anchor
    source = replace_once(source, signer_anchor, signer_helpers, "APK signature and version compatibility checks")
    updater.write_text(source, encoding="utf-8")

    manifest = root / "app/src/main/AndroidManifest.xml"
    manifest_source = manifest.read_text(encoding="utf-8")
    receiver_declaration = """        <receiver
            android:name=".data.HybridMusicInstallReceiver"
            android:exported="false" />
"""
    if 'android:name=".data.HybridMusicInstallReceiver"' not in manifest_source:
        manifest_source = replace_once(
            manifest_source, "    </application>",
            receiver_declaration + "    </application>",
            "Hybrid Music package install result receiver declaration",
        )
    manifest.write_text(manifest_source, encoding="utf-8")

    receiver = root / "app/src/main/java/com/music/bitchord/data/HybridMusicInstallReceiver.kt"
    receiver.parent.mkdir(parents=True, exist_ok=True)
    receiver.write_text(
        """package com.music.bitchord.data

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import java.io.File

/** Removes the update APK only after Android confirms installation success. */
class HybridMusicInstallReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)
        when (status) {
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                @Suppress("DEPRECATION")
                val confirmation = intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)
                if (confirmation == null) {
                    AppUpdateChecker.onInstallStatus(
                        PackageInstaller.STATUS_FAILURE,
                        "Android requires installation confirmation but provided no confirmation screen",
                    )
                } else {
                    AppUpdateChecker.onInstallStatus(status, null)
                    val launched = runCatching {
                        context.startActivity(confirmation.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                    }.isSuccess
                    if (!launched) AppUpdateChecker.onInstallStatus(
                        PackageInstaller.STATUS_FAILURE,
                        "Android install confirmation could not be opened",
                    )
                }
            }
            PackageInstaller.STATUS_SUCCESS -> {
                intent.getStringExtra(EXTRA_APK_PATH)?.let { File(it).delete() }
                File(context.cacheDir, "updates").listFiles()
                    ?.filter { it.name.endsWith(".part") }?.forEach { it.delete() }
                AppUpdateChecker.onInstallStatus(status, null)
            }
            else -> {
                AppUpdateChecker.onInstallStatus(
                    status,
                    intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE),
                )
            }
        }
    }

    companion object {
        const val ACTION_INSTALL_STATUS = "com.zeein.hybridmusic.UPDATE_INSTALL_STATUS"
        const val EXTRA_APK_PATH = "com.zeein.hybridmusic.EXTRA_UPDATE_APK_PATH"
    }
}
""",
        encoding="utf-8",
    )

    test_file = root / "app/src/test/java/com/music/bitchord/AppUpdateDownloadTest.kt"
    test_source = test_file.read_text(encoding="utf-8")
    test_source = replace_once(
        test_source,
        "        assertNull(AppUpdateChecker.verifyDownload(null, null, file))",
        """        assertTrue(
            AppUpdateChecker.verifyDownload(null, null, file)?.contains("SHA-256") == true,
        )""",
        "test requires an explicit release checksum",
    )
    test_source = replace_once(
        test_source,
        "        assertTrue(AppUpdateChecker.verifyDownload(payload.size + 1L, null, file)!!.contains(\"size\"))",
        "        assertTrue(AppUpdateChecker.verifyDownload(payload.size + 1L, sha256(payload), file)!!.contains(\"size\"))",
        "size mismatch test supplies a valid digest to reach size validation",
    )
    if "signerCompatibilityRequiresTheInstalledCertificate" not in test_source:
        closing = test_source.rfind("\n}")
        if closing < 0:
            raise SystemExit("AppUpdateDownloadTest: class closing brace not found")
        tests = """
    @Test
    fun signerCompatibilityRequiresTheInstalledCertificate() {
        assertTrue(AppUpdateChecker.areSignerDigestsCompatible(setOf("cert-a"), setOf("cert-a")))
        assertFalse(AppUpdateChecker.areSignerDigestsCompatible(setOf("cert-a"), setOf("cert-b")))
        assertFalse(AppUpdateChecker.areSignerDigestsCompatible(emptySet(), setOf("cert-a")))
    }

    @Test
    fun updateVersionCodeMustIncrease() {
        assertTrue(AppUpdateChecker.isNewerVersionCode(159L, 160L))
        assertFalse(AppUpdateChecker.isNewerVersionCode(160L, 160L))
        assertFalse(AppUpdateChecker.isNewerVersionCode(160L, 159L))
    }
"""
        test_source = test_source[:closing] + tests + test_source[closing:]
    if "installerStatusesRemainObservable" not in test_source:
        closing = test_source.rfind("\n}")
        if closing < 0:
            raise SystemExit("AppUpdateDownloadTest: class closing brace not found")
        test = """
    @Test
    fun installerStatusesRemainObservable() {
        AppUpdateChecker.onInstallStatus(
            android.content.pm.PackageInstaller.STATUS_PENDING_USER_ACTION,
            null,
        )
        assertTrue(AppUpdateChecker.download.value is AppUpdateChecker.DownloadState.Installing)

        AppUpdateChecker.onInstallStatus(
            android.content.pm.PackageInstaller.STATUS_FAILURE,
            "signature mismatch",
        )
        val failed = AppUpdateChecker.download.value as AppUpdateChecker.DownloadState.Failed
        assertEquals("signature mismatch", failed.message)

        AppUpdateChecker.onInstallStatus(android.content.pm.PackageInstaller.STATUS_SUCCESS, null)
        assertTrue(AppUpdateChecker.download.value is AppUpdateChecker.DownloadState.Installed)
    }
"""
        test_source = test_source[:closing] + test + test_source[closing:]
    if "assetDigestAndUrlValidationFailClosed" not in test_source:
        closing = test_source.rfind("\n}")
        if closing < 0:
            raise SystemExit("AppUpdateDownloadTest: class closing brace not found")
        tests = """
    @Test
    fun assetDigestAndUrlValidationFailClosed() {
        assertTrue(AppUpdateChecker.isValidSha256(sha256(payload)))
        assertFalse(AppUpdateChecker.isValidSha256("g".repeat(64)))
        assertFalse(AppUpdateChecker.isValidSha256("a".repeat(63)))
        assertTrue(AppUpdateChecker.isSecureAssetUrl("https://github.com/example/app.apk"))
        assertFalse(AppUpdateChecker.isSecureAssetUrl("http://github.com/example/app.apk"))
        assertFalse(AppUpdateChecker.isSecureAssetUrl("https:///missing-host.apk"))
        assertFalse(AppUpdateChecker.isSecureAssetUrl("https://user@example.com/app.apk"))
    }
"""
        test_source = test_source[:closing] + tests + test_source[closing:]
    test_file.write_text(test_source, encoding="utf-8")

    selection_test_file = root / "app/src/test/java/com/music/bitchord/UpdateAssetSelectionTest.kt"
    selection_test_source = selection_test_file.read_text(encoding="utf-8")
    selection_test_source = replace_once(
        selection_test_source,
        '''    private fun apk(name: String) =
        """{"name":"$name","browser_download_url":"https://x/$name","state":"uploaded"}"""
''',
        '''    private fun apk(name: String) =
        """{"name":"$name","browser_download_url":"https://x/$name","state":"uploaded","digest":"sha256:${"a".repeat(64)}","size":100}"""
''',
        "release asset selection fixtures must include valid GitHub integrity metadata",
    )
    selection_test_source = replace_once(
        selection_test_source,
        """    @Test
    fun `TV skips a newer release that has no TV APK`() {
""",
        """    @Test
    fun `assets without a valid SHA-256 are not selectable`() {
        val incomplete = Json.parseToJsonElement(
            """ + '"""{"assets":[{"name":"BitChordTV-v1.11.apk","browser_download_url":"https://x/tv.apk","state":"uploaded","size":100}]}"""' + """,
        ).jsonObject
        assertNull(AppUpdateChecker.selectUpdateApk(incomplete, emptyList(), "BitChordTV-"))
    }

    @Test
    fun `assets without HTTPS URLs are not selectable`() {
        val insecure = Json.parseToJsonElement(
            """ + '"""{"assets":[{"name":"BitChordTV-v1.11.apk","browser_download_url":"http://x/tv.apk","state":"uploaded","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","size":100}]}"""' + """,
        ).jsonObject
        assertNull(AppUpdateChecker.selectUpdateApk(insecure, emptyList(), "BitChordTV-"))
    }

    @Test
    fun `TV skips a newer release that has no TV APK`() {
""",
        "cover secure asset filtering in update selection tests",
    )
    selection_test_file.write_text(selection_test_source, encoding="utf-8")

    feature_patcher = Path(__file__).with_name("apply_hybrid_music_features.py")
    if not feature_patcher.is_file():
        raise SystemExit(f"Hybrid Music feature patch is missing: {feature_patcher}")
    subprocess.run([sys.executable, str(feature_patcher), str(root)], check=True)

    print("PASS: updater reads the Hybrid Music GitHub Releases feed.")
    print("PASS: SHA-256, package identity, increasing versionCode and signing certificate are checked.")
    print("PASS: PackageInstaller callback removes the temporary APK only after successful installation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
