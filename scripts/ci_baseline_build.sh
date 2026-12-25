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
mkdir -p "$signing_dir"
keytool -genkeypair -v -storetype PKCS12 -keystore "$signing_dir/hybrid-ci.p12" -storepass hybrid-ci -alias hybrid -keypass hybrid-ci -keyalg RSA -keysize 2048 -validity 1 -dname "CN=Hybrid Music CI"
export ORG_GRADLE_PROJECT_storeFile="$signing_dir/hybrid-ci.p12"
export ORG_GRADLE_PROJECT_storePassword=hybrid-ci
export ORG_GRADLE_PROJECT_keyAlias=hybrid
export ORG_GRADLE_PROJECT_keyPassword=hybrid-ci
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
  grep -F "versionCode='159'" <<< "$badging"
  cp "$apk" artifact/apks/
done
sha256sum artifact/apks/*.apk > artifact/SHA256SUMS
printf '%s\n' "BITCHORD-PRIMARY INTEGRATION CANDIDATE" "version 4.0.0 (159)" "Temporary CI signing key" > artifact/BUILD-STATUS.txt
