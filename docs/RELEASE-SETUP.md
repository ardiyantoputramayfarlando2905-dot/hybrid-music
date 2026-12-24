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

## 4. Run the release workflow

After this workflow file is merged into `main`:

1. Open the repository **Actions** tab.
2. Select **Publish Hybrid Music Release**.
3. Press **Run workflow** and select branch `main`.
4. Enter a version such as `1.0.0`; the workflow creates tag `v1.0.0`.
5. Enter an Android `versionCode` greater than the previous APK (the first release defaults to `158`; increase it for each later release).
6. Keep **prerelease** enabled for the initial candidate.
7. Only tick **confirm_device_tested** after installing and testing that exact candidate on a real Android device.
8. Start the workflow.

The workflow builds the single FOSS APK, runs the DSD decoder unit tests, checks APK archive/signature/alignment/package identity/native libraries, creates a source archive and SHA-256 checksums, then publishes the Release using the workflow's `contents: write` permission.

## Safety and release notes

- This workflow is manual; ordinary pushes and pull requests do not publish public releases.
- It refuses to run from a branch other than `main`.
- It refuses to publish without the permanent signing secrets and device-test confirmation.
- It does not use the temporary CI key from `baseline.yml`.
- The APK is built from the pinned Metrolist and BitChord source revisions recorded in the integration workflow.
