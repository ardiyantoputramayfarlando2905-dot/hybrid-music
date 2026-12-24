# Hybrid Music Release Setup

This guide prepares the first public/pre-release build. Do not send signing passwords, the keystore file, or its Base64 contents in chat.

## 1. Create a permanent Android signing keystore

Create a PKCS12 keystore using a trusted JDK installation:

```bash
keytool -genkeypair -v \
  -storetype PKCS12 \
  -keystore hybrid-music-release.p12 \
  -alias hybrid-music \
  -keyalg RSA -keysize 2048 -validity 10000
```

Choose strong passwords and store them safely. Keep at least one offline backup of `hybrid-music-release.p12`. If this keystore is lost, future APKs cannot update an installation signed with it.

Do not commit the keystore to the repository and do not upload it as a public Release asset.

## 2. Convert the keystore to Base64

Linux/macOS:

```bash
base64 < hybrid-music-release.p12 | tr -d '\n'
```

Windows PowerShell:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("hybrid-music-release.p12"))
```

Copy the resulting Base64 value locally. Do not paste it into an issue, pull request, README, or chat.

## 3. Add four repository Actions secrets

Open **Settings → Secrets and variables → Actions → New repository secret**:

https://github.com/ardiyantoputramayfarlando2905-dot/hybrid-music/settings/secrets/actions

Create these exact secret names:

| Secret name | Value |
|---|---|
| `RELEASE_KEYSTORE_BASE64` | Entire Base64 output from step 2 |
| `RELEASE_KEYSTORE_PASSWORD` | Keystore password |
| `RELEASE_KEY_ALIAS` | `hybrid-music` (or the alias you chose) |
| `RELEASE_KEY_PASSWORD` | Password for that key |

The workflow reads these secrets only during the release build. They are not written into the source tree or release assets.

## 4. Build and test a signed candidate first

After this workflow file is merged into `main` and the four secrets are configured:

1. Open the repository **Actions** tab.
2. Select **Publish Hybrid Music Release** and press **Run workflow** on branch `main`.
3. Choose `candidate` for `release_mode`.
4. Enter a version such as `1.0.0` and Android `versionCode` `158` for the first release.
5. Start the workflow. It builds and verifies the APK, then uploads a private-to-the-repository Actions artifact for 14 days. It does **not** create a public Release.
6. Download the candidate artifact from the completed run, install the APK on your Android device, and test installation, normal playback, and the DSD/DST files you intend to support.

## 5. Publish only after testing

After the candidate passed device testing:

1. Run **Publish Hybrid Music Release** again on `main`.
2. Use the **same version name and versionCode** that you tested.
3. Choose `publish` for `release_mode`.
4. Tick `confirm_device_tested`.
5. Keep `prerelease` enabled for the initial public candidate unless you explicitly intend a stable release.
6. Start the workflow.

Publish mode rebuilds and verifies the same source commit/version, creates the GitHub Release, and uploads the APK, source archive, SHA-256 checksums, build information, and license notices using `contents: write`.

The release workflow is manual. Normal pushes and pull requests never publish a public Release automatically.

## Safety and release notes

- This workflow is manual; ordinary pushes and pull requests do not publish public releases.
- It refuses to run from a branch other than `main`.
- It refuses to publish without the permanent signing secrets and device-test confirmation.
- It does not use the temporary CI key from `baseline.yml`.
- The APK is built from the pinned Metrolist and BitChord source revisions recorded in the integration workflow.
