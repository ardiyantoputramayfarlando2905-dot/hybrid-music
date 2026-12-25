# Hybrid Music Release Setup

Hybrid Music already has published Android releases. **Use the exact same permanent signing keystore that signed the existing v1.0.0–v3.0.0 APKs. Never generate a replacement keystore for an update.** A different key will prevent Android from installing the new app over an existing Hybrid Music installation.

Do not send signing passwords, the keystore file, or its Base64 contents in chat.

## 1. Reuse the existing release key

If the repository's four release Actions secrets are already configured, keep them unchanged. The BitChord-primary release workflow reads the same secret names as the previous Hybrid Music release workflow:

- \`RELEASE_KEYSTORE_BASE64\`
- \`RELEASE_KEYSTORE_PASSWORD\`
- \`RELEASE_KEY_ALIAS\`
- \`RELEASE_KEY_PASSWORD\`

If the old secrets are missing, restore them only from the original keystore backup and its saved passwords. Do not create a new key as a workaround.

The key must match the signing certificate recorded in the existing GitHub release APKs. The public certificate fingerprint is available in each release's \`APK-SIGNATURE.txt\`; compare it locally using the original keystore before running the candidate workflow.

## 2. Verify or restore repository Actions secrets

Open [Hybrid Music Actions secrets](https://github.com/ardiyantoputramayfarlando2905-dot/hybrid-music/settings/secrets/actions).

| Secret | Value |
|---|---|
| \`RELEASE_KEYSTORE_BASE64\` | Base64 of the original Hybrid Music release keystore |
| \`RELEASE_KEYSTORE_PASSWORD\` | Original keystore password |
| \`RELEASE_KEY_ALIAS\` | Original release key alias |
| \`RELEASE_KEY_PASSWORD\` | Original private-key password |

Keep an offline backup of the original keystore. Losing it prevents future APKs from updating current installations.

## 3. Build a signed migration candidate

After the BitChord-primary changes are merged to \`main\`:

1. Open Actions and select **Publish Hybrid Music Release**.
2. Run on \`main\` using \`candidate\` mode.
3. Use version \`3.1.0\` and Android versionCode \`158\`; later builds must increase the code.
4. Download the signed candidate artifact.
5. Verify its signing certificate fingerprint matches the existing releases before installation.
6. Back up important data, then test upgrade installation over the current Hybrid Music package. Check playlists, liked songs, listening history, settings, downloads and backups before accepting the migration.

The baseline CI workflow uses a temporary key. Its APK cannot update an installation signed with the permanent release key.

## 4. Publish only after the candidate passes

Run the manual workflow again on \`main\`, using the exact version and versionCode that passed testing. Choose \`publish\`, confirm the real-device test, and keep \`prerelease\` enabled unless a stable release is explicitly intended.

The release workflow reads \`integration/feature-map.json\` and refuses public publishing while \`release_ready\` or \`data_migration_verified\` is false.

The workflow publishes APK variants, the source archive, checksums, build details and license notices. Ordinary pushes and pull requests never publish a release.

## Release gates

- Do not replace the signing key.
- Do not publish while Metrolist-to-BitChord data migration is unverified.
- Keep the installed application ID \`com.zeein.hybridmusic\`.
- A source file existing upstream is not proof that it works on the target device.
- Unique Metrolist donor features must remain pending until they are ported and tested.
- Preserve GPL-3.0 and third-party notices.
