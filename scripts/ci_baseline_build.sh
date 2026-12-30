#!/usr/bin/env bash
set -euo pipefail
sdkmanager "platforms;android-37.0" "build-tools;37.0.0" "cmake;3.22.1" "ndk;30.0.16248370"
# API 37.0 is published under android-37.0; AGP resolves compileSdk=37 as android-37.
ln -sfn "$ANDROID_HOME/platforms/android-37.0" "$ANDROID_HOME/platforms/android-37"
python3 scripts/prepare_bitchord_base.py upstream/bitchord
cd upstream/bitchord
chmod +x ./gradlew
GRADLE_VERSION=9.8.1
GRADLE_SHA256=dce76f55f8e251a3a1f130eb120f30b3d271de2b76c9b0729d316b5a1b6dc01f
./gradlew wrapper --gradle-version="$GRADLE_VERSION" --distribution-type=bin --gradle-distribution-sha256-sum="$GRADLE_SHA256"
./gradlew wrapper --gradle-version="$GRADLE_VERSION" --distribution-type=bin --gradle-distribution-sha256-sum="$GRADLE_SHA256"
./gradlew --version | tee "$RUNNER_TEMP/hybrid-music-gradle-version.txt"
grep -F "Gradle $GRADLE_VERSION" "$RUNNER_TEMP/hybrid-music-gradle-version.txt"
grep -F "distributionSha256Sum=$GRADLE_SHA256" gradle/wrapper/gradle-wrapper.properties
signing_dir="$RUNNER_TEMP/hybrid-signing"
project_dir="$PWD"
mkdir -p "$signing_dir"
cleanup_signing() {
  rm -f "$project_dir/keystore.properties" "$signing_dir/hybrid-ci.p12"
}
trap cleanup_signing EXIT
keytool -genkeypair -v -storetype PKCS12 -keystore "$signing_dir/hybrid-ci.p12" -storepass hybrid-ci -alias hybrid -keypass hybrid-ci -keyalg RSA -keysize 2048 -validity 1 -dname "CN=Hybrid Music CI"
# BitChord's app and TV modules explicitly load rootProject/keystore.properties.
# Gradle project-property environment variables are not read by that code path.
cat > "$project_dir/keystore.properties" <<EOF
storeFile=$signing_dir/hybrid-ci.p12
storePassword=hybrid-ci
keyAlias=hybrid
keyPassword=hybrid-ci
EOF
chmod 600 "$project_dir/keystore.properties"
keytool -list -keystore "$signing_dir/hybrid-ci.p12" -storepass hybrid-ci -alias hybrid >/dev/null
./gradlew :shared:jvmTest :sharedUi:jvmTest :app:testProdDebugUnitTest :app:assembleProdRelease :tv:assembleProdRelease :wearos:assembleProdRelease --no-daemon --max-workers=2 --stacktrace
cd ../..
shopt -s nullglob
apks=(upstream/bitchord/app/build/outputs/apk/prod/release/*.apk)
test ${#apks[@]} -ge 1
apksigner="$(find "$ANDROID_HOME/build-tools" -type f -name apksigner | sort -V | tail -n 1)"
zipalign="$(find "$ANDROID_HOME/build-tools" -type f -name zipalign | sort -V | tail -n 1)"
aapt="$(find "$ANDROID_HOME/build-tools" -type f -name aapt | sort -V | tail -n 1)"
mkdir -p artifact/apks
for apk in "${apks[@]}"; do
  unzip -t "$apk" >/dev/null
  "$apksigner" verify --verbose --print-certs "$apk"
  "$zipalign" -c -v 4 "$apk"
  badging="$("$aapt" dump badging "$apk")"
  grep -F "package: name='com.zeein.hybridmusic'" <<< "$badging"
  grep -F "application-label:'Hybrid Music'" <<< "$badging"
  grep -F "versionCode='167'" <<< "$badging"
  cp "$apk" artifact/apks/
done
sha256sum artifact/apks/*.apk > artifact/SHA256SUMS
printf '%s\n' "BITCHORD-PRIMARY INTEGRATION CANDIDATE" "version 7.1.5 (167)" "Temporary CI signing key — not upgrade-compatible with the permanent release key" > artifact/BUILD-STATUS.txt
