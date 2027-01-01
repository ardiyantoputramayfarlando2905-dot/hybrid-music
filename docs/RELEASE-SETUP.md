# Hybrid Music Release Setup

Hybrid Music already has published Android releases. **Use the exact same permanent signing keystore that signed all previously published Hybrid Music APKs (the latest public release verified for this repository is v7.1.5 / versionCode 167). Never generate a replacement keystore for an update.** A different key will prevent Android from installing the new app over an existing Hybrid Music installation.

Do not send signing passwords, the keystore file, or its Base64 contents in chat.

## 1. Reuse the existing release key

If the repository's four release Actions secrets are already configured, keep them unchanged. The BitChord-primary release workflow reads the same secret names as the previous Hybrid Music release workflow:

- `RELEASE_KEYSTORE_BASE64`
- `RELEASE_KEYSTORE_PASSWORD`
- `RELEASE_KEY_ALIAS`
- `RELEASE_KEY_PASSWORD`

If the old secrets are missing, restore them only from the original keystore backup and its saved passwords. Do not create a new key as a workaround.

The workflow downloads the most recent published Hybrid Music APK, compares its certificate SHA-256 with the certificate exported from the configured keystore, and checks that the requested versionCode exceeds the previous release. A mismatch stops before building and reports which signing secret must be restored.

## 2. Verify or restore repository Actions secrets

Open [Hybrid Music Actions secrets](https://github.com/ardiyantoputramayfarlando2905-dot/hybrid-music/settings/secrets/actions).

| Secret | Value |
|---|---|
| `RELEASE_KEYSTORE_BASE64` | Base64 of the original Hybrid Music release keystore |
| `RELEASE_KEYSTORE_PASSWORD` | Original keystore password |
| `RELEASE_KEY_ALIAS` | Original release key alias |
| `RELEASE_KEY_PASSWORD` | Original private-key password |

Keep an offline backup of the original keystore. Losing it prevents future APKs from updating current installations.

## 3. Pinned build toolchain

| Component | Version |
|---|---:|
| Gradle Wrapper | 9.8.1 |
| Android Gradle Plugin | 9.4.1 |
| Kotlin Gradle Plugin | 2.5.0 |
| Compose Multiplatform | 1.12.1 |
| JDK | 17 |
| JavaScript GitHub Actions runtime | Node.js 24 |

The Gradle distribution is pinned with its official SHA-256 checksum. Shared KMP modules use the Android-KMP library plugin; Android app modules use AGP built-in Kotlin.

## 4. Build a signed migration candidate

After the BitChord-primary changes are merged to `main`:

1. Open Actions and select **Publish Hybrid Music Release**.
2. Run on `main` using `candidate` mode.
3. The current workflow defaults to version `7.1.6` and Android versionCode `168`, both higher than the latest public v7.1.5 / 167 release. Confirm the latest release before each build; later builds must also increase the code.
4. Download the signed candidate artifact.
5. Verify its signing certificate fingerprint matches the existing releases before installation.
6. Back up important data, then test upgrade installation over the current Hybrid Music package. Check playlists, liked songs, listening history, settings, downloads and backups before accepting the migration.

The baseline CI workflow uses a temporary key. Its APK cannot update an installation signed with the permanent release key.

## 5. Publish only after the candidate passes

Run the manual workflow on `main`, using a version and versionCode higher than the latest public release. Choose `publish` and confirm that the exact build was tested on a real Android device. Leave `prerelease` disabled for a stable public release. For a pre-release, use a distinct version such as `7.1.6-beta1` and enable `prerelease`.  The in-app updater's Stable / Pre-release / Both preference determines which published channel is checked.

The release workflow reads `integration/feature-map.json`. Its `release_ready` and `data_migration_verified` flags are true, and its maintainer-performed real-device validation record is dated `2027-01-01`. The publish gate also checks that the record identifies physical Android real-device testing and explicitly keeps unintegrated Metrolist donor features out of the release scope. The workflow still requires the explicit device-test confirmation input and a valid permanent signing key.

The workflow publishes APK variants, the source archive, checksums, build details and license notices. Ordinary pushes and pull requests never publish a release.

## Release gates

- Do not replace the signing key.
- Do not publish while Metrolist-to-BitChord data migration is unverified.
- Keep the installed application ID `com.zeein.hybridmusic`.
- A source file existing upstream is not proof that it works on the target device.
- Unique Metrolist donor features must remain pending until they are ported and tested.
- Preserve GPL-3.0 and third-party notices.
