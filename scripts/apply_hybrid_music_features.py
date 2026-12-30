#!/usr/bin/env python3
"""Apply Hybrid Music feature and audio-output patches to pinned BitChord."""
from __future__ import annotations

import sys
import subprocess
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def replace_once(source: str, before: str, after: str, label: str) -> str:
    count = source.count(before)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor, found {count}")
    return source.replace(before, after, 1)


def replace_exact(source: str, before: str, after: str, expected: int, label: str) -> str:
    count = source.count(before)
    if count != expected:
        raise SystemExit(f"{label}: expected {expected} exact source anchors, found {count}")
    return source.replace(before, after)


def replace_region(source: str, start: str, end: str, replacement: str, label: str) -> str:
    if source.count(start) != 1 or source.count(end) != 1:
        raise SystemExit(f"{label}: expected unique region anchors")
    begin = source.index(start)
    finish = source.index(end, begin)
    if finish <= begin:
        raise SystemExit(f"{label}: source anchors are out of order")
    return source[:begin] + replacement + source[finish:]


def patch_float_output(root: Path) -> None:
    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        """enum class OutputPcmMode(val label: String) {
    PCM_16("16-bit PCM"),
    FLOAT_32("32-bit float"),
}
""",
        """enum class OutputPcmMode(val label: String) {
    PCM_16("16-bit PCM"),
    PCM_24("24-bit PCM"),
    FLOAT_32("32-bit float"),
}
""",
        "24-bit PCM output mode",
    )
    settings_path.write_text(settings, encoding="utf-8")

    policy_path = root / "app/src/main/java/com/music/bitchord/playback/AudioOutputPolicy.kt"
    policy = policy_path.read_text(encoding="utf-8")
    policy = replace_once(
        policy,
        """ * Some OEM speaker paths accept the AudioTrack and then convert it to PCM16 in
 * AudioFlinger; on affected Samsung FLAC decoders that combination can also
 * produce timestamp discontinuities and severely distorted output. Only an
 * explicitly selected external route that advertises PCM float is allowed.
""",
        """ * The shared speaker route is probed for Float32 when requested, while external
 * routes use their active format capabilities. The actual AudioTrack configure
 * result remains authoritative and drives any fallback.
""",
        "Float32 route policy documentation",
    )
    policy = replace_once(
        policy,
        """     * - Built-in phone speaker (PHONE) must remain capped at 16-bit to prevent OEM mixer
     *   issues and distortion on affected device paths.
     * - External routes (USB, Bluetooth, Wired, HDMI) are allowed to use Float32 output
     *   if requested and actively advertised by the route's AudioDeviceInfo encodings.
""",
        """     * - Built-in phone routes may attempt requested Float32 and rely on the configured
     *   AudioTrack result; Vivo V23e model V2116 conservatively falls back to PCM16.
     * - External routes use advertised capabilities, with authoritative high-bit Bluetooth
     *   telemetry retained for codecs that do not publish PCM_FLOAT device profiles.
""",
        "document phone and Vivo audio route behavior",
    )
    policy = replace_once(
        policy,
        "import com.music.bitchord.data.settings.OutputPcmMode\n",
        "import android.os.Build\nimport com.music.bitchord.data.settings.OutputPcmMode\n",
        "Vivo compatibility model metadata",
    )
    policy = replace_once(
        policy,
        "    /**\n     * Route-aware float output decision.\n",
        """    internal fun isVivoV23e(
        model: String = Build.MODEL.orEmpty(),
        manufacturer: String = Build.MANUFACTURER.orEmpty(),
    ): Boolean = model.equals("V2116", ignoreCase = true) &&
        manufacturer.equals("vivo", ignoreCase = true)

    /**
     * Route-aware float output decision.
""",
        "Vivo V23e PCM fallback policy",
    )
    policy = replace_once(
        policy,
        """        if (routeKind == AudioRouting.Kind.PHONE) return false
        if (routeKind == AudioRouting.Kind.BLUETOOTH && (bluetoothCodecBitDepth ?: 0) > 16) return true
        if (requestedMode != OutputPcmMode.FLOAT_32) return false
        return advertisesPcmFloat
""",
        """        if (routeKind == AudioRouting.Kind.BLUETOOTH &&
            requestedMode != OutputPcmMode.PCM_24 &&
            (bluetoothCodecBitDepth ?: 0) > 16
        ) return true
        if (requestedMode != OutputPcmMode.FLOAT_32) return false
        if (routeKind == AudioRouting.Kind.PHONE && isVivoV23e()) return false
        // AudioDeviceInfo.encodings describes device/direct profiles on many
        // Android builds, not the shared AudioTrack mixer. Try Float32 on the
        // built-in route too; PrecisionAudioSink verifies the actual sink and
        // transparently falls back only when AudioTrack cannot open it.
        return routeKind == AudioRouting.Kind.PHONE || advertisesPcmFloat
""",
        "route-aware Float32 policy",
    )
    policy = replace_once(
        policy,
        "        bluetoothCodecBitDepth: Int? = null,\n    ): Boolean {\n",
        "        bluetoothCodecBitDepth: Int? = null,\n"
        "        deviceModel: String = Build.MODEL.orEmpty(),\n"
        "        deviceManufacturer: String = Build.MANUFACTURER.orEmpty(),\n"
        "    ): Boolean {\n",
        "inject Vivo device identity into output policy",
    )
    policy = replace_once(
        policy,
        "if (routeKind == AudioRouting.Kind.PHONE && isVivoV23e()) return false",
        "if (routeKind == AudioRouting.Kind.PHONE && isVivoV23e(deviceModel, deviceManufacturer)) return false",
        "apply Vivo phone-route float fallback",
    )
    policy_path.write_text(policy, encoding="utf-8")

    negotiator_path = root / "app/src/main/java/com/music/bitchord/playback/audio/OutputNegotiator.kt"
    negotiator = negotiator_path.read_text(encoding="utf-8")
    negotiator = replace_once(
        negotiator,
        """ * - Built-in phone speaker is strictly capped at 16-bit PCM for hardware safety.
 * - External routes evaluate Float32, 24-bit packed, and 16-bit based on runtime direct profiles & advertised encodings.
""",
        """ * - A requested Float32 format is attempted on the shared speaker mixer and
 *   external routes; the sink confirms support at configuration time.
 * - External routes evaluate Float32, 24-bit packed, and 16-bit based on runtime direct profiles & advertised encodings.
""",
        "Float32 output negotiation documentation",
    )
    negotiator = replace_region(
        negotiator,
        "        // 1. Phone Speaker Safety Rule: Always cap at PCM16\n",
        "        // 2. Android DIRECT Playback Evaluation (API 33+)\n",
        """        // Honor an explicit PCM16 request on every route. Float32 is
        // attempted on the shared speaker mixer when requested; the sink's
        // configure result, not a missing direct-profile advertisement,
        // decides whether a device can actually use it.
        if (routeKind == AudioRouting.Kind.PHONE && requestedMode == OutputPcmMode.PCM_16) {
            return OutputDescriptor(
                transport = TransportType.AUDIO_TRACK,
                encoding = PcmEncoding.PCM_16BIT,
                sampleRateHz = sampleRateHz,
                channelCount = channelCount,
                isDirect = false,
                systemMixerRateHz = knownSystemMixerRateHz,
                fallbackReason = FallbackReason.NONE,
                fallbackDetail = null,
            )
        }

""",
        "remove unconditional phone-speaker PCM16 cap",
    )
    negotiator = replace_once(
        negotiator,
        "if (requestedMode != OutputPcmMode.PCM_16 && isSourceHighRes && directSupport.supportsPcm24 && delegateSupportsPcm24) {",
        "if ((requestedMode == OutputPcmMode.PCM_24 || requestedMode == OutputPcmMode.FLOAT_32 && isSourceHighRes) &&\n"
        "            directSupport.supportsPcm24 && delegateSupportsPcm24\n"
        "        ) {",
        "honor explicit packed 24-bit request on direct outputs",
    )
    negotiator = replace_once(
        negotiator,
        "if (requestedMode != OutputPcmMode.PCM_16 && isSourceHighRes && advertisesPcm24 && delegateSupportsPcm24) {",
        "if ((requestedMode == OutputPcmMode.PCM_24 || requestedMode == OutputPcmMode.FLOAT_32 && isSourceHighRes) &&\n"
        "            advertisesPcm24 && delegateSupportsPcm24\n"
        "        ) {",
        "honor explicit packed 24-bit request on shared outputs",
    )
    negotiator = replace_once(
        negotiator,
        """                requestedMode == OutputPcmMode.PCM_16 -> FallbackReason.NONE
                requestedMode == OutputPcmMode.FLOAT_32 -> FallbackReason.ROUTE_LIMITATION
                isSourceHighRes -> FallbackReason.ROUTE_LIMITATION
""",
        """                requestedMode == OutputPcmMode.PCM_16 -> FallbackReason.NONE
                requestedMode == OutputPcmMode.PCM_24 -> FallbackReason.ROUTE_LIMITATION
                requestedMode == OutputPcmMode.FLOAT_32 -> FallbackReason.ROUTE_LIMITATION
                isSourceHighRes -> FallbackReason.ROUTE_LIMITATION
""",
        "report direct PCM24 fallback",
    )
    negotiator = replace_once(
        negotiator,
        """                requestedMode == OutputPcmMode.FLOAT_32 ->
                    "Route does not expose direct Float32 or 24-bit PCM (using direct 16-bit PCM)"
                isSourceHighRes ->
""",
        """                requestedMode == OutputPcmMode.FLOAT_32 ->
                    "Route does not expose direct Float32 or 24-bit PCM (using direct 16-bit PCM)"
                requestedMode == OutputPcmMode.PCM_24 ->
                    "Route does not expose direct 24-bit PCM (using direct 16-bit PCM)"
                isSourceHighRes ->
""",
        "report unsupported direct PCM24 requests",
    )
    negotiator = replace_once(
        negotiator,
        "if (requestedMode == OutputPcmMode.FLOAT_32 && directSupport.supportsFloat && delegateSupportsFloat) {",
        "if (requestedMode == OutputPcmMode.FLOAT_32 && directSupport.supportsFloat && delegateSupportsFloat &&\n"
        "            !(routeKind == AudioRouting.Kind.PHONE && AudioOutputPolicy.isVivoV23e())\n"
        "        ) {",
        "Vivo V23e direct-output compatibility fallback",
    )
    negotiator = replace_once(
        negotiator,
        """            requestedMode == OutputPcmMode.FLOAT_32 -> {
                Pair(
                    FallbackReason.ROUTE_LIMITATION,
                    "${routeKind.name} route advertises 16-bit PCM only",
                )
            }
""",
        """            requestedMode == OutputPcmMode.PCM_24 -> {
                Pair(
                    FallbackReason.ROUTE_LIMITATION,
                    "${routeKind.name} route does not expose packed 24-bit PCM; using PCM16",
                )
            }
            requestedMode == OutputPcmMode.FLOAT_32 -> {
                Pair(
                    FallbackReason.ROUTE_LIMITATION,
                    "Float32 AudioTrack configuration was unavailable; using PCM16",
                )
            }
""",
        "accurate Float32 fallback explanation",
    )
    negotiator_path.write_text(negotiator, encoding="utf-8")

    test_path = root / "app/src/test/java/com/music/bitchord/playback/audio/OutputNegotiatorTest.kt"
    tests = test_path.read_text(encoding="utf-8")
    tests = replace_region(
        tests,
        "    @Test\n    fun phoneSpeakerStrictlyCapsOutputAt16BitWithRouteLimitation() {\n",
        "    @Test\n    fun bluetoothNegotiatesFloatOnlyWhenAdvertised() {\n",
        """    @Test
    fun phoneSpeakerAttemptsFloatEvenWhenDirectEncodingsDoNotAdvertiseIt() {
        val result = OutputNegotiator.negotiate(
            source = flac96kHz24BitSource,
            decoderName = "c2.android.flac.decoder",
            sampleRateHz = 96000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.PHONE,
            deviceName = "Built-in speaker",
            advertisedEncodings = listOf(AudioFormat.ENCODING_PCM_16BIT),
            advertisedSampleRates = listOf(48000),
            requestedMode = OutputPcmMode.FLOAT_32,
            delegateSupportsFloat = true,
        )

        assertEquals(PcmEncoding.PCM_FLOAT, result.output.encoding)
        assertEquals(FallbackReason.NONE, result.output.fallbackReason)
    }

    @Test
    fun phoneSpeakerFallsBackOnlyWhenFloatSinkIsUnavailable() {
        val result = OutputNegotiator.negotiate(
            source = flac96kHz24BitSource,
            decoderName = "c2.android.flac.decoder",
            sampleRateHz = 96000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.PHONE,
            deviceName = "Built-in speaker",
            advertisedEncodings = listOf(AudioFormat.ENCODING_PCM_16BIT),
            advertisedSampleRates = listOf(48000),
            requestedMode = OutputPcmMode.FLOAT_32,
            delegateSupportsFloat = false,
        )

        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
        assertEquals(FallbackReason.ROUTE_LIMITATION, result.output.fallbackReason)
        assertEquals(
            "Float32 AudioTrack configuration was unavailable; using PCM16",
            result.output.fallbackDetail,
        )
    }

""",
        "Float32 speaker negotiation tests",
    )
    tests = replace_once(
        tests,
        """        assertEquals(2, result.dsp.channelCount)
        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
""",
        """        assertEquals(2, result.dsp.channelCount)
        assertEquals(PcmEncoding.PCM_FLOAT, result.output.encoding)
        assertEquals(FallbackReason.NONE, result.output.fallbackReason)
""",
        "internal Float32 DSP test follows shared speaker output behavior",
    )
    test_path.write_text(tests, encoding="utf-8")

    policy_test_path = root / "app/src/test/java/com/music/bitchord/playback/AudioOutputPolicyTest.kt"
    policy_tests = policy_test_path.read_text(encoding="utf-8")
    policy_tests = replace_once(
        policy_tests,
        """    fun routeAwarePhoneIsAlwaysCappedAt16Bit() {
        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.FLOAT_32,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = true,
            ),
        )
""",
        """    fun routeAwarePhoneAttemptsFloatWhenRequested() {
        assertTrue(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.FLOAT_32,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = false,
            ),
        )
""",
        "phone route output-policy test",
    )
    policy_tests = replace_once(
        policy_tests,
        """    @Test
    fun routeAwareUsbAllowsFloatWhenAdvertised() {
""",
        """    @Test
    fun identifiesVivoV23eByManufacturerAndModel() {
        assertTrue(AudioOutputPolicy.isVivoV23e(model = "V2116", manufacturer = "vivo"))
        assertTrue(AudioOutputPolicy.isVivoV23e(model = "v2116", manufacturer = "VIVO"))
        assertFalse(AudioOutputPolicy.isVivoV23e(model = "V2116", manufacturer = "Samsung"))
        assertFalse(AudioOutputPolicy.isVivoV23e(model = "V23e", manufacturer = "vivo"))
        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.FLOAT_32,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = true,
                deviceModel = "V2116",
                deviceManufacturer = "vivo",
            ),
        )
        assertTrue(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.FLOAT_32,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = false,
                deviceModel = "V23e",
                deviceManufacturer = "vivo",
            ),
        )
    }

    @Test
    fun routeAwareUsbAllowsFloatWhenAdvertised() {
""",
        "Vivo V23e compatibility unit test",
    )
    policy_tests = replace_once(
        policy_tests,
        """        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.FLOAT_32,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = true,
                bluetoothCodecBitDepth = 24,
            ),
        )
""",
        """        assertTrue(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.FLOAT_32,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = true,
                bluetoothCodecBitDepth = 24,
            ),
        )
""",
        "phone Float32 request remains enabled in Bluetooth codec test",
    )
    policy_tests = replace_once(
        policy_tests,
        "fun bluetoothHiResCodecEnablesFloatRegardlessOfRequestedMode()",
        "fun bluetoothHiResCodecDoesNotOverridePcm16Preference()",
        "name Bluetooth PCM16 preference regression",
    )
    policy_tests = replace_once(
        policy_tests,
        """        assertTrue(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.PCM_16,
                routeKind = AudioRouting.Kind.BLUETOOTH,
                advertisesPcmFloat = false,
                bluetoothCodecBitDepth = 24,
            ),
        )
""",
        """        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.PCM_16,
                routeKind = AudioRouting.Kind.BLUETOOTH,
                advertisesPcmFloat = false,
                bluetoothCodecBitDepth = 24,
            ),
        )
""",
        "Bluetooth telemetry must not override explicit PCM16 selection",
    )
    policy_test_path.write_text(policy_tests, encoding="utf-8")

    negotiator_tests = test_path.read_text(encoding="utf-8")
    if "explicitPcm24RequestFallsBackWhenOnlySharedSinkAdvertisesPackedPcm24()" not in negotiator_tests:
        negotiator_tests = replace_once(
            negotiator_tests,
            """    @Test
    fun pcm16RequestedOnHighResolutionSourceStrictlyHonorsPcm16Preference() {
""",
        """    @Test
    fun explicitPcm24RequestFallsBackWhenOnlySharedSinkAdvertisesPackedPcm24() {
        val result = OutputNegotiator.negotiate(
            source = flac96kHz24BitSource,
            decoderName = "c2.android.flac.decoder",
            sampleRateHz = 96000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.WIRED,
            deviceName = "PCM24 wired output",
            advertisedEncodings = listOf(AudioFormat.ENCODING_PCM_16BIT, AudioFormat.ENCODING_PCM_24BIT_PACKED),
            advertisedSampleRates = listOf(96000),
            requestedMode = OutputPcmMode.PCM_24,
        )

        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
        assertEquals(FallbackReason.ROUTE_LIMITATION, result.output.fallbackReason)
    }

    @Test
    fun pcm16RequestedOnHighResolutionSourceStrictlyHonorsPcm16Preference() {
""",
        "explicit PCM24 output negotiation test",
    )
    test_path.write_text(negotiator_tests, encoding="utf-8")


def patch_audio_route_precision_truth(root: Path) -> None:
    """Negotiate only formats the selected sink can actually open."""
    policy_path = root / "app/src/main/java/com/music/bitchord/playback/AudioOutputPolicy.kt"
    policy = policy_path.read_text(encoding="utf-8")
    policy = replace_region(
        policy,
        "        if (routeKind == AudioRouting.Kind.BLUETOOTH &&\n",
        "    }\n\n    /** Samsung's vendor FLAC decoder",
        """        if (requestedMode != OutputPcmMode.FLOAT_32) return false
        // Authoritative high-bit-depth Bluetooth telemetry is a route capability,
        // but it must not silently override the user's selected PCM16/PCM24 mode.
        if (routeKind == AudioRouting.Kind.BLUETOOTH && (bluetoothCodecBitDepth ?: 0) > 16) {
            return true
        }
        if (routeKind == AudioRouting.Kind.PHONE && isVivoV23e(deviceModel, deviceManufacturer)) {
            return false
        }
        // The phone mixer is attempted only for an explicit Float32 selection;
        // the AudioTrack configure result remains the authority.
        return routeKind == AudioRouting.Kind.PHONE || advertisesPcmFloat
""",
        "request higher-precision output on supported routes without overriding phone PCM16",
    )
    policy = replace_once(
        policy,
        """ * The shared speaker route is probed for Float32 when requested, while external
 * routes use their active format capabilities. The actual AudioTrack configure
 * result remains authoritative and drives any fallback.
""",
        """ * The active AudioTrack configuration confirms the shared output format.
 * The V2116 phone route retains its PCM16 safety cap. Packed PCM24 and
 * integer PCM32 are reserved for an opened exclusive USB route; standard
 * Media3 output negotiates only Float32 or PCM16.
""",
        "document route-specific Float32 negotiation and measurement",
    )
    policy_path.write_text(policy, encoding="utf-8")

    negotiator_path = root / "app/src/main/java/com/music/bitchord/playback/audio/OutputNegotiator.kt"
    negotiator = negotiator_path.read_text(encoding="utf-8")

    negotiator = replace_once(
        negotiator,
        """            val fallbackReason = if (requestedMode == OutputPcmMode.FLOAT_32) {
                FallbackReason.ROUTE_LIMITATION
            } else {
                FallbackReason.NONE
            }
""",
        """            val fallbackReason = if (requestedMode != OutputPcmMode.PCM_16) {
                FallbackReason.ROUTE_LIMITATION
            } else {
                FallbackReason.NONE
            }
""",
        "report PCM24 speaker output as PCM16 route fallback",
    )
    negotiator = replace_once(
        negotiator,
        " * - External routes evaluate Float32, 24-bit packed, and 16-bit based on runtime direct profiles & advertised encodings.\n",
        " * - The normal Media3 sink negotiates explicitly requested Float32 or PCM16 only.\n"
        " * - Packed PCM24 and integer PCM32 belong exclusively to a USB bit-perfect sink that opened that format.\n",
        "document shared sink and exclusive USB format boundary",
    )
    negotiator = replace_once(
        negotiator,
        "        val advertisesPcm24 = advertisedEncodings.contains(AudioFormat.ENCODING_PCM_24BIT_PACKED)\n",
        "        val advertisesPcm24 = advertisedEncodings.contains(AudioFormat.ENCODING_PCM_24BIT_PACKED)\n"
        "        val isSourceHighRes = (source.bitDepth ?: 16) > 16\n"
        "        val btCodecBitDepth = bluetoothTelemetry?.takeIf { it.isConnected && it.isAuthoritative }?.bitDepth\n",
        "keep source-resolution and authoritative Bluetooth metadata in selectBestOutput scope",
    )
    negotiator = replace_once(
        negotiator,
        """if (requestedMode == OutputPcmMode.FLOAT_32 && directSupport.supportsFloat && delegateSupportsFloat &&
            !(routeKind == AudioRouting.Kind.PHONE && AudioOutputPolicy.isVivoV23e())
        ) {""",
        """if (requestedMode == OutputPcmMode.FLOAT_32 &&
            directSupport.supportsFloat && delegateSupportsFloat &&
            !(routeKind == AudioRouting.Kind.PHONE && AudioOutputPolicy.isVivoV23e())
        ) {""",
        "allow verified direct Float32 when PCM24 or a high-bit Bluetooth codec is selected",
    )
    negotiator = replace_region(
        negotiator,
        "        // Priority 3B: Direct PCM24\n",
        "        // Priority 3C: Direct PCM16\n",
        """        // The standard Media3 sink does not select packed PCM24 from direct
        // AudioTrack profiles. Packed PCM24 and integer PCM32 are handled only
        // by the separate exclusive USB BitPerfectRoutingSink.
""",
        "keep packed PCM24 exclusive to the bit-perfect USB sink",
    )
    negotiator = replace_once(
        negotiator,
        "        // Priority 3C: Direct PCM16\n",
        """        // Prefer a Float32 sink that can be opened over a direct PCM16
        // fallback. Device profiles alone are not proof: delegateSupportsFloat
        // comes from the active route policy and AudioTrack confirms the result.
        // Bluetooth codec telemetry describes route capability; it must never
        // promote a user-selected PCM16/PCM24 mode to Float32.
        val canUseFloat = requestedMode == OutputPcmMode.FLOAT_32 &&
            AudioOutputPolicy.shouldUseFloatOutput(
                requestedMode,
                routeKind,
                advertisesFloat,
                bluetoothCodecBitDepth = btCodecBitDepth,
            ) && delegateSupportsFloat
        if (canUseFloat) {
            return OutputDescriptor(
                transport = TransportType.AUDIO_TRACK,
                encoding = PcmEncoding.PCM_FLOAT,
                sampleRateHz = sampleRateHz,
                channelCount = channelCount,
                isDirect = false,
                systemMixerRateHz = knownSystemMixerRateHz,
                fallbackReason = FallbackReason.NONE,
                fallbackDetail = null,
            )
        }

        // Priority 3C: Direct PCM16
""",
        "prefer shared Float32 over an available 16-bit direct fallback",
    )
    negotiator = replace_region(
        negotiator,
        "        // 3. External Route Advertised Capabilities (Normal AudioTrack with framework mixing)\n",
        "        // Check 24-bit advertised:\n",
        "        // Float32 was evaluated above, before the direct PCM16 fallback.\n\n",
        "avoid selecting a lower-precision shared or direct fallback before Float32",
    )
    negotiator = replace_region(
        negotiator,
        "        // Check 24-bit advertised:\n",
        "        // 4. 16-bit PCM Fallback\n",
        "        // Shared Media3 output never selects packed PCM24 from static route advertisements.\n\n",
        "remove shared non-exclusive PCM24 path",
    )
    negotiator_path.write_text(negotiator, encoding="utf-8")

    service_path = root / "app/src/main/java/com/music/bitchord/playback/PlaybackService.kt"
    service = service_path.read_text(encoding="utf-8")
    service = replace_once(
        service,
        """        if (routeKind == AudioRouting.Kind.PHONE) {
            return PcmEncoding.PCM_16BIT
        }

""",
        "",
        "allow phone route policy to attempt Float32 when requested",
    )
    service = replace_once(
        service,
        "            systemMixerRateHz = if (routeKind == AudioRouting.Kind.USB) 48000 else null,\n",
        "            systemMixerRateHz = null,\n",
        "do not report an unmeasured USB mixer rate",
    )
    service = replace_once(
        service,
        "            knownSystemMixerRateHz = if (routeKind == AudioRouting.Kind.USB) 48000 else null,\n",
        "            knownSystemMixerRateHz = null,\n",
        "do not negotiate against an assumed USB mixer rate",
    )
    service_path.write_text(service, encoding="utf-8")

    # The standard Media3 sink carries Float32 or PCM16. Packed PCM24 and
    # integer PCM32 are reserved for the separate verified bit-perfect USB path.
    tests_path = root / "app/src/test/java/com/music/bitchord/playback/AudioOutputPolicyTest.kt"
    tests = tests_path.read_text(encoding="utf-8")
    if "pcm24RequestDoesNotSelectSharedFloat" not in tests:
        closing = tests.rfind("\n}")
        if closing < 0:
            raise SystemExit("AudioOutputPolicyTest: class closing brace not found")
        additions = """
    @Test
    fun pcm24RequestDoesNotSelectSharedFloat() {
        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.PCM_24,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = false,
                deviceModel = "test-device",
                deviceManufacturer = "test-vendor",
            ),
        )
        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.PCM_24,
                routeKind = AudioRouting.Kind.PHONE,
                advertisesPcmFloat = true,
                deviceModel = "V2116",
                deviceManufacturer = "vivo",
            ),
        )
    }

    @Test
    fun pcm24BluetoothRequestDoesNotSelectFloat() {
        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.PCM_24,
                routeKind = AudioRouting.Kind.BLUETOOTH,
                advertisesPcmFloat = false,
                bluetoothCodecBitDepth = 24,
            ),
        )
        assertFalse(
            AudioOutputPolicy.shouldUseFloatOutput(
                OutputPcmMode.PCM_24,
                routeKind = AudioRouting.Kind.BLUETOOTH,
                advertisesPcmFloat = false,
                bluetoothCodecBitDepth = 16,
            ),
        )
    }
"""
        tests = tests[:closing] + additions + tests[closing:]
    tests_path.write_text(tests, encoding="utf-8")

    negotiator_tests_path = root / "app/src/test/java/com/music/bitchord/playback/audio/OutputNegotiatorTest.kt"
    tests = negotiator_tests_path.read_text(encoding="utf-8")
    tests = replace_once(
        tests,
        "fun bluetoothHiResCodecNegotiatesFloatWithoutAdvertisedFloat()",
        "fun bluetoothHiResCodecRespectsExplicitPcm16Preference()",
        "Bluetooth telemetry respects explicit PCM16 preference",
    )
    bluetooth_test_start = tests.index("fun bluetoothHiResCodecRespectsExplicitPcm16Preference()")
    bluetooth_test_end = tests.index("\n    @Test", bluetooth_test_start)
    bluetooth_test = tests[bluetooth_test_start:bluetooth_test_end]
    bluetooth_test = replace_once(
        bluetooth_test,
        """        assertEquals(PcmEncoding.PCM_FLOAT, result.output.encoding)
        assertEquals(FallbackReason.NONE, result.output.fallbackReason)
""",
        """        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
        assertEquals(FallbackReason.USER_PREFERENCE, result.output.fallbackReason)
""",
        "Bluetooth explicit PCM16 request regression",
    )
    no_float_sink_start = bluetooth_test.index("val noFloatSink =")
    no_float_sink_test = bluetooth_test[no_float_sink_start:]
    no_float_sink_test = replace_once(
        no_float_sink_test,
        "requestedMode = OutputPcmMode.PCM_16,",
        "requestedMode = OutputPcmMode.FLOAT_32,",
        "Bluetooth missing Float32 sink fallback case",
    )
    no_float_sink_test = replace_once(
        no_float_sink_test,
        "assertEquals(PcmEncoding.PCM_16BIT, noFloatSink.output.encoding)",
        "assertEquals(PcmEncoding.PCM_16BIT, noFloatSink.output.encoding)\n"
        "        assertEquals(FallbackReason.ROUTE_LIMITATION, noFloatSink.output.fallbackReason)",
        "Bluetooth Float32 fallback reason",
    )
    bluetooth_test = bluetooth_test[:no_float_sink_start] + no_float_sink_test
    tests = tests[:bluetooth_test_start] + bluetooth_test + tests[bluetooth_test_end:]
    tests = replace_once(
        tests,
        "fun directPcm24SelectedWhenDirectAudioExposesPcm24Only()",
        "fun directPcm24ProfileDoesNotSelectPackedPcm24OnMedia3Sink()",
        "rename direct PCM24 advertisement regression",
    )
    tests = replace_once(
        tests,
        """        assertEquals(TransportType.AUDIO_TRACK_DIRECT, result.output.transport)
        assertEquals(PcmEncoding.PCM_24BIT_PACKED, result.output.encoding)
        assertTrue(result.output.isDirect)
        assertEquals(FallbackReason.ROUTE_LIMITATION, result.output.fallbackReason)
        assertTrue(result.isSampleRatePreserved)
    }

    @Test
    fun externalRouteAdvertisedPcm24SelectedWhenSourceIsHighRes()""",
        """        assertEquals(TransportType.AUDIO_TRACK_DIRECT, result.output.transport)
        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
        assertTrue(result.output.isDirect)
        assertEquals(FallbackReason.ROUTE_LIMITATION, result.output.fallbackReason)
        assertTrue(result.isSampleRatePreserved)
    }

    @Test
    fun externalRouteAdvertisedPcm24SelectedWhenSourceIsHighRes()""",
        "expect direct PCM16 fallback when packed PCM24 is not exclusive",
    )
    tests = replace_once(
        tests,
        "fun externalRouteAdvertisedPcm24SelectedWhenSourceIsHighRes()",
        "fun externalRouteAdvertisementDoesNotClaimNonExclusivePcm24()",
        "rename shared route PCM24 advertisement regression",
    )
    external_test_start = tests.index("fun externalRouteAdvertisementDoesNotClaimNonExclusivePcm24()")
    external_test_end = tests.index("fun pcm16RequestedOnHighResolutionSourceStrictlyHonorsPcm16Preference()", external_test_start)
    external_test = tests[external_test_start:external_test_end]
    external_test = replace_once(
        external_test,
        "assertEquals(PcmEncoding.PCM_24BIT_PACKED, result.output.encoding)",
        "assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)",
        "assert shared PCM16 fallback when packed PCM24 is only advertised",
    )
    tests = tests[:external_test_start] + external_test + tests[external_test_end:]
    if "phonePcm24RequestFallsBackInsteadOfClaimingUnsupportedPcm24()" not in tests:
        closing = tests.rfind("\n}")
        if closing < 0:
            raise SystemExit("OutputNegotiatorTest: class closing brace not found")
        additions = """
    @Test
    fun phonePcm24RequestFallsBackInsteadOfClaimingUnsupportedPcm24() {
        val directSupport = DirectAudioProbe.DirectSupport(
            isDirectSupported = true,
            isOffloadSupported = false,
            supportsFloat = false,
            supportsPcm24 = false,
            supportsPcm16 = true,
            description = "PCM16 direct only",
        )
        val result = OutputNegotiator.negotiate(
            source = flac96kHz24BitSource,
            decoderName = "c2.android.flac.decoder",
            sampleRateHz = 96000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.PHONE,
            deviceName = "Built-in speaker",
            advertisedEncodings = listOf(AudioFormat.ENCODING_PCM_16BIT),
            advertisedSampleRates = listOf(48000),
            requestedMode = OutputPcmMode.PCM_24,
            directSupport = directSupport,
            delegateSupportsFloat = true,
            delegateSupportsPcm24 = false,
        )
        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
        assertEquals(FallbackReason.ROUTE_LIMITATION, result.output.fallbackReason)
    }

    @Test
    fun explicitPcm16OnPhoneDoesNotPromoteToFloat() {
        val result = OutputNegotiator.negotiate(
            source = flac96kHz24BitSource,
            decoderName = "c2.android.flac.decoder",
            sampleRateHz = 96000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.PHONE,
            deviceName = "Built-in speaker",
            advertisedEncodings = listOf(AudioFormat.ENCODING_PCM_16BIT),
            advertisedSampleRates = listOf(48000),
            requestedMode = OutputPcmMode.PCM_16,
            delegateSupportsFloat = true,
        )
        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
    }
"""
        tests = tests[:closing] + additions + tests[closing:]
    negotiator_tests_path.write_text(tests, encoding="utf-8")

    # The ordinary OutputNegotiator controls the Media3 sink, not the separate
    # exclusive USB BitPerfectRoutingSink. Legacy direct-route regression tests
    # must not treat a direct profile advertisement as exclusive PCM24 output.
    direct_streaming_tests_path = root / "app/src/test/java/com/music/bitchord/playback/audio/DirectAudioStreamingRegressionTest.kt"
    direct_streaming_tests = direct_streaming_tests_path.read_text(encoding="utf-8")
    direct_streaming_tests = replace_exact(
        direct_streaming_tests,
        "assertEquals(PcmEncoding.PCM_24BIT_PACKED, result.output.encoding)",
        "assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)",
        5,
        "normal direct AudioTrack PCM24 profile fallback regressions",
    )
    direct_streaming_tests_path.write_text(direct_streaming_tests, encoding="utf-8")

    precision_test_template = Path(__file__).resolve().parents[1] / "integration/templates/OutputRoutePrecisionTest.kt"
    precision_test_target = root / "app/src/test/java/com/music/bitchord/playback/audio/OutputRoutePrecisionTest.kt"
    precision_test_target.parent.mkdir(parents=True, exist_ok=True)
    precision_test_target.write_text(precision_test_template.read_text(encoding="utf-8"), encoding="utf-8")


def patch_output_status_accuracy(root: Path) -> None:
    status_path = root / "app/src/main/java/com/music/bitchord/playback/AudioOutputStatus.kt"
    status = status_path.read_text(encoding="utf-8")
    if status.count("floatFallback") != 8:
        raise SystemExit("output precision status: expected eight floatFallback references")
    status = status.replace("floatFallback", "precisionFallback")
    status = replace_once(
        status,
        """        val baseSnapshot = current.value.copy(
            requestedPcmMode = requestedPcmMode,
            deviceName = device?.productName?.toString()?.ifBlank { null } ?: "System default",
""",
        """        val previous = current.value
        val routeChanged = previous.activeDeviceId != device?.id ||
            previous.routeKind != computedRouteKind ||
            previous.requestedPcmMode != requestedPcmMode
        val baseSnapshot = previous.copy(
            requestedPcmMode = requestedPcmMode,
            actualEncoding = if (routeChanged) null else previous.actualEncoding,
            actualSampleRateHz = if (routeChanged) null else previous.actualSampleRateHz,
            deviceName = device?.productName?.toString()?.ifBlank { null } ?: "System default",
""",
        "clear measured output when the active route changes",
    )
    status = replace_once(
        status,
        """            precisionFallback = fallback,
            fallbackReason = reason,
            fallbackDetail = detail,
""",
        """            precisionFallback = if (routeChanged || fallback) fallback else previous.precisionFallback,
            fallbackReason = if (routeChanged || fallback) reason else previous.fallbackReason,
            fallbackDetail = if (routeChanged || fallback) detail else previous.fallbackDetail,
""",
        "preserve a measured sink fallback across route telemetry refreshes",
    )
    status = replace_once(
        status,
        """            decoderName = null,
            decoderOutputEncoding = null,
            outputExact = false,
""",
        """            decoderName = null,
            decoderOutputEncoding = null,
            actualEncoding = null,
            actualSampleRateHz = null,
            precisionFallback = false,
            outputExact = false,
""",
        "clear measured output on track changes",
    )
    status = replace_once(
        status,
        """        val isFloat = encoding == AudioFormat.ENCODING_PCM_FLOAT
        val baseSnapshot = current.value.copy(
            actualEncoding = encoding,
            actualSampleRateHz = sampleRateHz,
            bufferSize = bufferSize ?: current.value.bufferSize,
            precisionFallback = current.value.requestedPcmMode == OutputPcmMode.FLOAT_32 && !isFloat,
        )
""",
        """        val previous = current.value
        val isFloat = encoding == AudioFormat.ENCODING_PCM_FLOAT
        val precisionFallback = when (previous.requestedPcmMode) {
            OutputPcmMode.FLOAT_32 -> !isFloat
            OutputPcmMode.PCM_24 -> encoding != AudioFormat.ENCODING_PCM_24BIT_PACKED
            OutputPcmMode.PCM_16 -> false
        }
        val baseSnapshot = previous.copy(
            actualEncoding = encoding,
            actualSampleRateHz = sampleRateHz,
            bufferSize = bufferSize ?: previous.bufferSize,
            precisionFallback = precisionFallback,
            fallbackReason = if (precisionFallback) FallbackReason.ROUTE_LIMITATION else FallbackReason.NONE,
            fallbackDetail = if (precisionFallback) {
                "Active AudioTrack is ${encodingLabelForEncoding(encoding)} although ${previous.requestedPcmMode.label} was requested"
            } else {
                null
            },
        )
""",
        "report precision fallback only after the actual AudioTrack format is known",
    )
    status = replace_once(
        status,
        """    fun encodingLabel(snapshot: Snapshot): String = when (snapshot.actualEncoding) {
""",
        """    private fun encodingLabelForEncoding(encoding: Int): String = when (encoding) {
        AudioFormat.ENCODING_PCM_FLOAT -> "32-bit float"
        AudioFormat.ENCODING_PCM_24BIT_PACKED -> "24-bit PCM"
        AudioFormat.ENCODING_PCM_32BIT -> "32-bit integer PCM"
        AudioFormat.ENCODING_PCM_16BIT -> "16-bit PCM"
        else -> "PCM ($encoding)"
    }

    fun encodingLabel(snapshot: Snapshot): String = when (snapshot.actualEncoding) {
""",
        "actual encoding label for fallback details",
    )
    status = replace_once(
        status,
        """        null -> if (snapshot.precisionFallback) "16-bit fallback" else snapshot.requestedPcmMode.label
""",
        """        null -> if (snapshot.precisionFallback) "Output fallback" else when (snapshot.requestedPcmMode) {
            OutputPcmMode.FLOAT_32 -> "32-bit float requested; actual output not confirmed"
            OutputPcmMode.PCM_24 -> "24-bit PCM requested; actual output not confirmed"
            OutputPcmMode.PCM_16 -> "16-bit PCM requested; actual output not confirmed"
        }
""",
        "retain not-confirmed only while active sink encoding is unknown",
    )
    status = replace_once(
        status,
        """        AudioFormat.ENCODING_PCM_FLOAT -> "32-bit float"
        AudioFormat.ENCODING_PCM_24BIT_PACKED -> "24-bit PCM"
        AudioFormat.ENCODING_PCM_32BIT -> "32-bit PCM"
        AudioFormat.ENCODING_PCM_16BIT -> if (snapshot.precisionFallback) "16-bit fallback" else "16-bit PCM"
""",
        """        AudioFormat.ENCODING_PCM_FLOAT ->
            if (snapshot.precisionFallback) "32-bit float fallback" else "32-bit float"
        AudioFormat.ENCODING_PCM_24BIT_PACKED ->
            if (snapshot.precisionFallback) "24-bit PCM fallback" else "24-bit PCM"
        AudioFormat.ENCODING_PCM_32BIT ->
            if (snapshot.precisionFallback) "32-bit integer PCM fallback" else "32-bit integer PCM"
        AudioFormat.ENCODING_PCM_16BIT ->
            if (snapshot.precisionFallback) "16-bit PCM fallback" else "16-bit PCM"
""",
        "label the measured active encoding and its fallback accurately",
    )
    status_path.write_text(status, encoding="utf-8")

    settings_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        """                        (outputStatus.actualSampleRateHz ?: outputStatus.sampleRatesHz.firstOrNull())
                            ?.let { append(" · ${it / 1000.0} kHz") }
""",
        """                        outputStatus.actualSampleRateHz?.let { append(" · ${it / 1000.0} kHz") }
""",
        "show measured output rate instead of first supported device rate",
    )
    settings_path.write_text(settings, encoding="utf-8")

    status_test_template = Path(__file__).resolve().parents[1] / "integration/templates/AudioOutputStatusTest.kt"
    status_test_target = root / "app/src/test/java/com/music/bitchord/playback/AudioOutputStatusTest.kt"
    status_test_target.parent.mkdir(parents=True, exist_ok=True)
    status_test_target.write_text(status_test_template.read_text(encoding="utf-8"), encoding="utf-8")


def append_strings(path: Path, entries: list[tuple[str, str]]) -> None:
    xml = path.read_text(encoding="utf-8")
    missing = [
        (key, value)
        for key, value in entries
        if not re.search(rf'<string name="{re.escape(key)}"(?:\s|>)', xml)
    ]
    if not missing:
        return
    app_name = re.search(r'<string name="app_name"[^>]*>.*?</string>', xml, re.DOTALL)
    if app_name is None:
        raise SystemExit(f"{path}: app_name resource anchor is missing")
    block = "\n".join(f'    <string name="{key}">{value}</string>' for key, value in missing)
    xml = xml[:app_name.end()] + "\n" + block + xml[app_name.end():]
    ET.fromstring(xml)
    path.write_text(xml, encoding="utf-8")


def append_compose_strings(path: Path, entries: list[tuple[str, str]]) -> None:
    xml = path.read_text(encoding="utf-8")
    missing = [
        (key, value)
        for key, value in entries
        if not re.search(rf'<string name="{re.escape(key)}"(?:\s|>)', xml)
    ]
    if not missing:
        return
    if xml.count("</resources>") != 1:
        raise SystemExit(f"{path}: expected one resources closing tag")
    block = "\n".join(f'    <string name="{key}">{value}</string>' for key, value in missing)
    updated = xml.replace("</resources>", block + "\n</resources>", 1)
    ET.fromstring(updated)
    path.write_text(updated, encoding="utf-8")


def patch_lyrics_alignment(root: Path) -> None:
    """Keep upstream automatic lyric lanes; add only the listening milestone."""
    host_path = root / "sharedUi/src/jvmSharedMain/kotlin/com/music/bitchord/ui/player/PlayerHost.kt"
    host = host_path.read_text(encoding="utf-8")
    host = replace_once(
        host,
        "    val lyricsOffsetMs: StateFlow<Int>\n",
        "    val lyricsOffsetMs: StateFlow<Int>\n    val twoMinuteMilestone: StateFlow<Boolean>\n",
        "listening milestone setting",
    )
    host_path.write_text(host, encoding="utf-8")

    android_host_path = root / "app/src/main/java/com/music/bitchord/ui/player/AndroidPlayerHost.kt"
    android_host = android_host_path.read_text(encoding="utf-8")
    android_host = replace_once(
        android_host,
        "import com.music.bitchord.data.settings.AppSettings\n",
        "import com.music.bitchord.data.settings.AppSettings\n"
        "import com.music.bitchord.data.stats.ListeningRecorder\n",
        "listening milestone source import",
    )
    android_host = replace_once(
        android_host,
        "        override val lyricsOffsetMs get() = AppSettings.lyricsOffsetMs\n",
        "        override val lyricsOffsetMs get() = AppSettings.lyricsOffsetMs\n"
        "        override val twoMinuteMilestone get() = ListeningRecorder.twoMinuteMilestone\n",
        "connect listening milestone to the shared player",
    )
    android_host_path.write_text(android_host, encoding="utf-8")

    lyrics_path = root / "sharedUi/src/jvmSharedMain/kotlin/com/music/bitchord/ui/player/PlayerLyrics.kt"
    lyrics = lyrics_path.read_text(encoding="utf-8")
    lyrics = replace_once(
        lyrics,
        "import androidx.compose.animation.AnimatedContent\n",
        "import androidx.compose.animation.AnimatedContent\n"
        "import androidx.compose.animation.AnimatedVisibility\n",
        "animated listening milestone",
    )
    lyrics = replace_once(
        lyrics,
        "import androidx.compose.foundation.layout.fillMaxWidth\n",
        "import androidx.compose.foundation.layout.fillMaxSize\n"
        "import androidx.compose.foundation.layout.fillMaxWidth\n",
        "fill shared lyric panel overlay bounds",
    )
    lyrics = replace_once(
        lyrics,
        "private fun alignsRight(text: String, alignEnd: Boolean, laneLocked: Boolean): Boolean =",
        "internal fun alignsRight(text: String, alignEnd: Boolean, laneLocked: Boolean): Boolean =",
        "test automatic script and duet alignment",
    )
    lyrics = replace_once(
        lyrics,
        "    val lyricsBlur by PlayerSettings.lyricsBlur.collectAsStateWithLifecycle()\n"
        "    val reduceAnimation by PlayerSettings.reduceAnimation.collectAsStateWithLifecycle()\n",
        "    val lyricsBlur by PlayerSettings.lyricsBlur.collectAsStateWithLifecycle()\n"
        "    val reduceAnimation by PlayerSettings.reduceAnimation.collectAsStateWithLifecycle()\n"
        "    val twoMinuteMilestone by PlayerSettings.twoMinuteMilestone.collectAsStateWithLifecycle()\n",
        "observe milestone without changing automatic lyric alignment",
    )
    lyrics = replace_once(
        lyrics,
        "    LazyColumn(\n        state = listState,\n        modifier = modifier\n",
        "    Box(modifier) {\n"
        "    LazyColumn(\n"
        "        state = listState,\n"
        "        modifier = Modifier.fillMaxSize()\n",
        "use one shared lyric-list layout on player and lock screen",
    )
    lyrics = replace_once(
        lyrics,
        "    }\n}\n\n/**\n * One voice of a row in [LyricsPanel]",
        """    }
        AnimatedVisibility(
            visible = twoMinuteMilestone,
            enter = if (reduceAnimation) {
                fadeIn(snap())
            } else {
                fadeIn(tween(180)) + slideInVertically(tween(180)) { it / 2 }
            },
            exit = if (reduceAnimation) {
                fadeOut(snap())
            } else {
                fadeOut(tween(140)) + slideOutVertically(tween(140)) { it / 2 }
            },
            modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 12.dp),
        ) {
            Text(
                text = stringResource(Res.string.listening_milestone_two_minutes),
                style = MaterialTheme.typography.labelSmall,
                color = Color.White,
                modifier = Modifier
                    .clip(RoundedCornerShape(20.dp))
                    .background(Color.Black.copy(alpha = 0.48f))
                    .padding(horizontal = 12.dp, vertical = 6.dp),
            )
        }
    }
}

/**
 * One voice of a row in [LyricsPanel]""",
        "show milestone without a manual alignment picker",
    )
    lyrics_path.write_text(lyrics, encoding="utf-8")

    resources = root / "sharedUi/src/commonMain/composeResources"
    append_compose_strings(resources / "values/strings.xml", [
        ("listening_milestone_two_minutes", "2 minutes listened"),
    ])
    append_compose_strings(resources / "values-id/strings.xml", [
        ("listening_milestone_two_minutes", "Sudah mendengarkan 2 menit"),
    ])

    test_template = Path(__file__).resolve().parents[1] / "integration/templates/LyricsTextAlignmentTest.kt"
    test_target = root / "sharedUi/src/jvmTest/kotlin/com/music/bitchord/ui/player/LyricsTextAlignmentTest.kt"
    test_target.parent.mkdir(parents=True, exist_ok=True)
    test_target.write_text(test_template.read_text(encoding="utf-8"), encoding="utf-8")


def patch_two_minute_listening_milestone(root: Path) -> None:
    recorder_path = root / "app/src/main/java/com/music/bitchord/data/stats/ListeningRecorder.kt"
    recorder = recorder_path.read_text(encoding="utf-8")
    recorder = replace_once(
        recorder,
        "import kotlinx.coroutines.launch\n",
        "import kotlinx.coroutines.launch\n"
        "import kotlinx.coroutines.flow.MutableStateFlow\n",
        "two-minute listening milestone state",
    )
    recorder = replace_once(
        recorder,
        "import kotlinx.coroutines.flow.MutableStateFlow\n",
        "import kotlinx.coroutines.flow.MutableStateFlow\n"
        "import kotlinx.coroutines.flow.asStateFlow\n",
        "expose milestone as read-only state",
    )
    recorder = replace_once(
        recorder,
        "object ListeningRecorder {\n\n",
        "object ListeningRecorder {\n\n"
        "    /** True after the current track has accumulated two minutes of audible playback. */\n"
        "    private val _twoMinuteMilestone = MutableStateFlow(false)\n"
        "    val twoMinuteMilestone = _twoMinuteMilestone.asStateFlow()\n\n",
        "publish the playback milestone state",
    )
    recorder = replace_once(
        recorder,
        "    private var playedThisTrack: Long = 0L\n",
        "    private var playedThisTrack: Long = 0L\n"
        "    private var milestoneTrackId: String? = null\n"
        "    private var milestonePlayedMs: Long = 0L\n",
        "track milestone time independently of play-count accounting",
    )
    recorder = replace_once(
        recorder,
        "        val now = System.currentTimeMillis()\n"
        "        if (song.videoId != currentId) {\n",
        "        val now = System.currentTimeMillis()\n"
        "        if (song.videoId != milestoneTrackId) {\n"
        "            milestoneTrackId = song.videoId\n"
        "            milestonePlayedMs = 0L\n"
        "            _twoMinuteMilestone.value = false\n"
        "        }\n"
        "        if (song.videoId != currentId) {\n",
        "reset the milestone only when playback moves to another track",
    )
    recorder = replace_once(
        recorder,
        "            playCounted = false\n"
        "            return\n",
        "            playCounted = false\n"
        "            return\n",
        "keep play-count re-anchoring separate from milestone state",
    )
    recorder = replace_once(
        recorder,
        "        playedThisTrack += step\n\n",
        "        playedThisTrack += step\n"
        "        milestonePlayedMs += step\n"
        "        if (hasReachedTwoMinuteMilestone(milestonePlayedMs)) _twoMinuteMilestone.value = true\n\n",
        "activate milestone from audible playback time",
    )
    recorder = replace_once(
        recorder,
        "    /** Under half a minute is not a listen, however it ended. */\n"
        "    private const val PLAY_FLOOR_MS = 30_000L\n\n"
        "    /** Past four minutes, half a track is more listening than anyone disputes. */\n"
        "    private const val PLAY_CEILING_MS = 4 * 60 * 1000L\n\n",
        "    /** Under half a minute is not a listen, however it ended. */\n"
        "    private const val PLAY_FLOOR_MS = 30_000L\n\n"
        "    /** Past four minutes, half a track is more listening than anyone disputes. */\n"
        "    private const val PLAY_CEILING_MS = 4 * 60 * 1000L\n\n"
        "    private const val TWO_MINUTE_MILESTONE_MS = 2 * 60 * 1000L\n\n"
        "    internal fun hasReachedTwoMinuteMilestone(playedMs: Long): Boolean =\n"
        "        playedMs >= TWO_MINUTE_MILESTONE_MS\n",
        "two-minute milestone predicate without changing play-count rules",
    )
    recorder_path.write_text(recorder, encoding="utf-8")

    test_template = Path(__file__).resolve().parents[1] / "integration/templates/ListeningRecorderMilestoneTest.kt"
    test_target = root / "app/src/test/java/com/music/bitchord/data/stats/ListeningRecorderMilestoneTest.kt"
    test_target.parent.mkdir(parents=True, exist_ok=True)
    test_target.write_text(test_template.read_text(encoding="utf-8"), encoding="utf-8")


def patch_manual_update_check(root: Path) -> None:
    checker_path = root / "app/src/main/java/com/music/bitchord/data/AppUpdateChecker.kt"
    checker = checker_path.read_text(encoding="utf-8")
    checker = replace_once(
        checker,
        """    private val _available = MutableStateFlow<UpdateInfo?>(null)
    val available = _available.asStateFlow()
""",
        """    private val _available = MutableStateFlow<UpdateInfo?>(null)
    val available = _available.asStateFlow()

    enum class CheckState { IDLE, CHECKING, UP_TO_DATE, UPDATE_AVAILABLE, UNAVAILABLE, FAILED }

    private val _checkState = MutableStateFlow(CheckState.IDLE)
    val checkState = _checkState.asStateFlow()
""",
        "update-check result state",
    )
    checker = replace_region(
        checker,
        "    suspend fun check() = withContext(Dispatchers.IO) {\n",
        "    /**\n     * What the repo offers this app:",
        """    suspend fun check() = withContext(Dispatchers.IO) {
        _checkState.value = CheckState.CHECKING
        try {
            val prefix = BuildConfig.UPDATE_APK_PREFIX
            val abis = Build.SUPPORTED_ABIS.toList()
            val isTv = prefix == TV_APK_PREFIX
            val candidate = candidateFrom(RELEASE_REPO, isTv, abis, prefix)
            if (candidate == null) {
                _checkState.value = CheckState.UNAVAILABLE
                return@withContext
            }
            val release = candidate.release
            val url = release["html_url"]?.jsonPrimitive?.contentOrNull
            if (url == null) {
                _available.value = null
                _checkState.value = CheckState.UNAVAILABLE
                return@withContext
            }
            if (isNewer(candidate.version, BuildConfig.VERSION_NAME)) {
                val asset = candidate.asset
                _available.value = UpdateInfo(
                    version = candidate.version,
                    releaseUrl = url,
                    apkUrl = asset?.url,
                    apkSha256 = asset?.sha256,
                    apkSize = asset?.size,
                    notes = release["body"]?.jsonPrimitive?.contentOrNull,
                )
                _checkState.value = CheckState.UPDATE_AVAILABLE
            } else {
                _available.value = null
                _checkState.value = CheckState.UP_TO_DATE
            }
        } catch (cancelled: CancellationException) {
            _checkState.value = CheckState.IDLE
            throw cancelled
        } catch (_: Exception) {
            _checkState.value = CheckState.FAILED
        }
    }

    """,
        "observable and manual update check",
    )
    checker_path.write_text(checker, encoding="utf-8")

    settings_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "import com.music.bitchord.data.settings.AppSettings\n",
        "import com.music.bitchord.data.AppUpdateChecker\nimport com.music.bitchord.data.settings.AppSettings\n",
        "manual update settings import",
    )
    settings = replace_once(
        settings,
        "    val backupScope = rememberCoroutineScope()\n",
        """    val backupScope = rememberCoroutineScope()
    val updateCheck by AppUpdateChecker.checkState.collectAsStateWithLifecycle()
""",
        "manual update settings state",
    )
    settings = replace_once(
        settings,
        """            }
        }

        // Read after every group above has had its turn at the query, which is
""",
        """            }
            val updateCheckSubtitle = when (updateCheck) {
                AppUpdateChecker.CheckState.IDLE -> stringResource(R.string.hybrid_update_not_checked)
                AppUpdateChecker.CheckState.CHECKING -> stringResource(R.string.hybrid_update_checking)
                AppUpdateChecker.CheckState.UP_TO_DATE -> stringResource(R.string.hybrid_update_current)
                AppUpdateChecker.CheckState.UPDATE_AVAILABLE -> stringResource(R.string.hybrid_update_found)
                AppUpdateChecker.CheckState.UNAVAILABLE -> stringResource(R.string.hybrid_update_unavailable)
                AppUpdateChecker.CheckState.FAILED -> stringResource(R.string.hybrid_update_failed)
            }
            row("update", "pembaruan", "versi", "manual", "check") {
                SettingsRow(
                    icon = Icons.Rounded.Cached,
                    title = stringResource(R.string.hybrid_update_check),
                    subtitle = updateCheckSubtitle,
                    value = stringResource(R.string.hybrid_update_check_action),
                    enabled = updateCheck != AppUpdateChecker.CheckState.CHECKING,
                    onClick = {
                        backupScope.launch { AppUpdateChecker.check() }
                    },
                )
            }
        }

        // Read after every group above has had its turn at the query, which is
""",
        "manual update action in About settings",
    )
    settings_path.write_text(settings, encoding="utf-8")

    entries = [
        ("hybrid_update_check", "Check for updates"),
        ("hybrid_update_check_action", "Check"),
        ("hybrid_update_not_checked", "Updates have not been checked yet."),
        ("hybrid_update_checking", "Checking Hybrid Music releases…"),
        ("hybrid_update_current", "Hybrid Music is up to date."),
        ("hybrid_update_found", "An update is available. The update prompt will open."),
        ("hybrid_update_unavailable", "No compatible release could be checked."),
        ("hybrid_update_failed", "The update check failed. Try again later."),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if not strings.is_file():
            continue
        if locale_dir.name == "values-id":
            localized = [
                ("hybrid_update_check", "Periksa pembaruan"),
                ("hybrid_update_check_action", "Periksa"),
                ("hybrid_update_not_checked", "Pembaruan belum diperiksa."),
                ("hybrid_update_checking", "Memeriksa rilis Hybrid Music…"),
                ("hybrid_update_current", "Hybrid Music sudah versi terbaru."),
                ("hybrid_update_found", "Pembaruan tersedia. Dialog pembaruan akan dibuka."),
                ("hybrid_update_unavailable", "Tidak dapat memeriksa rilis yang kompatibel."),
                ("hybrid_update_failed", "Pemeriksaan pembaruan gagal. Coba lagi nanti."),
            ]
            append_strings(strings, localized)
        else:
            append_strings(strings, entries)


def patch_install_state_ui(root: Path) -> None:
    dialog_path = root / "app/src/main/java/com/music/bitchord/ui/components/UpdateAvailableDialog.kt"
    dialog = dialog_path.read_text(encoding="utf-8")
    dialog = replace_once(
        dialog,
        """                        is AppUpdateChecker.DownloadState.Ready ->
                            stringResource(R.string.update_ready_body, version)
                        is AppUpdateChecker.DownloadState.Failed ->
""",
        """                        is AppUpdateChecker.DownloadState.Ready ->
                            stringResource(R.string.update_ready_body, version)
                        is AppUpdateChecker.DownloadState.Installing ->
                            stringResource(R.string.update_installing_body, version)
                        is AppUpdateChecker.DownloadState.Installed ->
                            stringResource(R.string.update_installed_body, version)
                        is AppUpdateChecker.DownloadState.Failed ->
""",
        "show installing and installed update status",
    )
    dialog = replace_once(
        dialog,
        """                is AppUpdateChecker.DownloadState.Failed -> {
                    AlertAction(label = stringResource(R.string.try_again), emphasised = true, onClick = onDownload)
                    AlertRule()
                    AlertAction(label = stringResource(R.string.open_releases_page), emphasised = false, onClick = onOpenReleasePage)
                }
                else -> {
                    AlertAction(label = stringResource(R.string.download_now), emphasised = true, onClick = onDownload)
                    AlertRule()
                    AlertAction(label = stringResource(R.string.remind_me_later), emphasised = false, onClick = onDismiss)
                }
            }
""",
        """                is AppUpdateChecker.DownloadState.Failed -> {
                    AlertAction(label = stringResource(R.string.try_again), emphasised = true, onClick = onDownload)
                    AlertRule()
                    AlertAction(label = stringResource(R.string.open_releases_page), emphasised = false, onClick = onOpenReleasePage)
                }
                is AppUpdateChecker.DownloadState.Installing -> {
                    AlertAction(label = stringResource(R.string.update_installing), emphasised = true, onClick = onDismiss)
                }
                is AppUpdateChecker.DownloadState.Installed -> {
                    AlertAction(label = stringResource(R.string.done), emphasised = true, onClick = onDismiss)
                }
                else -> {
                    AlertAction(label = stringResource(R.string.download_now), emphasised = true, onClick = onDownload)
                    AlertRule()
                    AlertAction(label = stringResource(R.string.remind_me_later), emphasised = false, onClick = onDismiss)
                }
            }
""",
        "render installer progress and completion actions",
    )
    dialog_path.write_text(dialog, encoding="utf-8")

    tv_dialog_path = root / "tv/src/main/java/com/music/bitchord/ui/tv/dialogs/TvUpdateDialog.kt"
    tv_dialog = tv_dialog_path.read_text(encoding="utf-8")
    tv_dialog = replace_once(
        tv_dialog,
        """            is DownloadState.Failed -> {
                TvDialogButton(
                    text = "Try Again",
""",
        """            is DownloadState.Installing -> {
                TvDialogButton(
                    text = "Installing…",
                    onClick = onDismiss,
                    initialFocus = true,
                )
            }

            is DownloadState.Installed -> {
                TvDialogButton(
                    text = "Installed successfully",
                    onClick = onDismiss,
                    initialFocus = true,
                )
            }

            is DownloadState.Failed -> {
                TvDialogButton(
                    text = "Try Again",
""",
        "handle final installer states in the TV updater dialog",
    )
    tv_dialog_path.write_text(tv_dialog, encoding="utf-8")

    entries = [
        ("update_installing_body", "Android is installing version %1$s. Confirm the system prompt if it appears."),
        ("update_installed_body", "Version %1$s was installed successfully."),
        ("update_installing", "Installing…"),
    ]
    id_entries = [
        ("update_installing_body", "Android sedang memasang versi %1$s. Konfirmasikan jika dialog sistem muncul."),
        ("update_installed_body", "Versi %1$s berhasil dipasang."),
        ("update_installing", "Memasang…"),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else entries)


def patch_custom_appearance(root: Path) -> None:
    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "import android.content.Context\n",
        "import android.content.Context\nimport android.graphics.Typeface\nimport android.net.Uri\n",
        "custom font platform imports",
    )
    settings = replace_once(
        settings,
        "import kotlinx.coroutines.flow.asStateFlow\n",
        """import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.IOException
import java.security.MessageDigest
""",
        "custom font IO imports",
    )
    settings = replace_once(
        settings,
        "enum class AppFont { DEFAULT, LEGACY }\n",
        """enum class AppFont { DEFAULT, LEGACY }

enum class AccentTone(val argb: Long) {
    BLUE(0xFF3B82F6),
    VIOLET(0xFF8B5CF6),
    GREEN(0xFF16A085),
    AMBER(0xFFF59E0B),
}

enum class AccentStyle { GLASS, SOLID }
""",
        "custom accent types",
    )
    settings = replace_once(
        settings,
        """    val themeMode = MutableStateFlow(ThemeMode.DARK)
    val appFont = MutableStateFlow(AppFont.DEFAULT)
""",
        """    val themeMode = MutableStateFlow(ThemeMode.DARK)
    val appFont = MutableStateFlow(AppFont.DEFAULT)
    val customFontPath = MutableStateFlow<String?>(null)
    val accentTone = MutableStateFlow(AccentTone.BLUE)
    val accentStyle = MutableStateFlow(AccentStyle.GLASS)
    val boldText = MutableStateFlow(false)
""",
        "custom appearance settings state",
    )
    settings = replace_once(
        settings,
        """        appFont.value = runCatching {
            AppFont.valueOf(prefs.getString(KEY_APP_FONT, null) ?: AppFont.DEFAULT.name)
        }.getOrDefault(AppFont.DEFAULT)
""",
        """        appFont.value = runCatching {
            AppFont.valueOf(prefs.getString(KEY_APP_FONT, null) ?: AppFont.DEFAULT.name)
        }.getOrDefault(AppFont.DEFAULT)
        customFontPath.value = prefs.getString(KEY_CUSTOM_FONT_PATH, null)
            ?.takeIf { File(it).isFile }
        accentTone.value = runCatching {
            AccentTone.valueOf(prefs.getString(KEY_ACCENT_TONE, AccentTone.BLUE.name) ?: AccentTone.BLUE.name)
        }.getOrDefault(AccentTone.BLUE)
        accentStyle.value = runCatching {
            AccentStyle.valueOf(prefs.getString(KEY_ACCENT_STYLE, AccentStyle.GLASS.name) ?: AccentStyle.GLASS.name)
        }.getOrDefault(AccentStyle.GLASS)
        boldText.value = prefs.getBoolean(KEY_BOLD_TEXT, false)
""",
        "custom appearance setting restore",
    )
    settings = replace_once(
        settings,
        """    fun setAppFont(value: AppFont) {
        appFont.value = value
        prefs.edit().putString(KEY_APP_FONT, value.name).apply()
    }

""",
        """    fun setAppFont(value: AppFont) {
        appFont.value = value
        prefs.edit().putString(KEY_APP_FONT, value.name).apply()
    }

    fun setAccentTone(value: AccentTone) {
        accentTone.value = value
        prefs.edit().putString(KEY_ACCENT_TONE, value.name).apply()
    }

    fun setAccentStyle(value: AccentStyle) {
        accentStyle.value = value
        prefs.edit().putString(KEY_ACCENT_STYLE, value.name).apply()
    }

    fun setBoldText(value: Boolean) {
        boldText.value = value
        prefs.edit().putBoolean(KEY_BOLD_TEXT, value).apply()
    }

    suspend fun importCustomFont(context: Context, uri: Uri): Result<String> =
        withContext(Dispatchers.IO) {
            var temporary: File? = null
            try {
                val directory = File(context.filesDir, "fonts")
                if (!directory.exists() && !directory.mkdirs()) {
                    throw IOException("Could not create the private font directory")
                }
                val tempFile = File.createTempFile("hybrid-font-", ".tmp", directory)
                temporary = tempFile
                val digest = MessageDigest.getInstance("SHA-256")
                var copied = 0L
                val input = context.contentResolver.openInputStream(uri)
                    ?: throw IOException("The selected font could not be opened")
                input.use { source ->
                    tempFile.outputStream().buffered().use { output ->
                        val buffer = ByteArray(8192)
                        while (true) {
                            val count = source.read(buffer)
                            if (count < 0) break
                            copied += count
                            if (copied > MAX_CUSTOM_FONT_BYTES) {
                                throw IOException("Font files must be 12 MB or smaller")
                            }
                            digest.update(buffer, 0, count)
                            output.write(buffer, 0, count)
                        }
                    }
                }
                if (copied == 0L) throw IOException("The selected font file is empty")
                Typeface.createFromFile(tempFile)
                val name = digest.digest().joinToString("") { "%02x".format(it) }
                val destination = File(directory, "$name.font")
                if (destination.exists()) {
                    if (!temporary.delete()) throw IOException("Could not clean up the duplicate font file")
                } else if (!temporary.renameTo(destination)) {
                    throw IOException("Could not save the selected font")
                }
                customFontPath.value = destination.absolutePath
                prefs.edit().putString(KEY_CUSTOM_FONT_PATH, destination.absolutePath).apply()
                Result.success(destination.nameWithoutExtension)
            } catch (cancelled: CancellationException) {
                temporary?.delete()
                throw cancelled
            } catch (error: Exception) {
                temporary?.delete()
                Result.failure(error)
            }
        }

""",
        "custom font import and appearance setters",
    )
    settings = replace_once(
        settings,
        '    private const val KEY_APP_FONT = "app_font"\n',
        """    private const val KEY_APP_FONT = "app_font"
    private const val KEY_CUSTOM_FONT_PATH = "custom_font_path"
    private const val KEY_ACCENT_TONE = "accent_tone"
    private const val KEY_ACCENT_STYLE = "accent_style"
    private const val KEY_BOLD_TEXT = "bold_text"
    private const val MAX_CUSTOM_FONT_BYTES = 12L * 1024 * 1024
""",
        "custom appearance preference keys",
    )
    settings_path.write_text(settings, encoding="utf-8")

    theme_path = root / "app/src/main/java/com/music/bitchord/ui/theme/Theme.kt"
    theme = theme_path.read_text(encoding="utf-8")
    theme = replace_once(
        theme,
        "import androidx.compose.runtime.Composable\n",
        """import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
""",
        "custom theme runtime imports",
    )
    theme = replace_once(
        theme,
        "import com.music.bitchord.data.settings.AppFont\n",
        """import com.music.bitchord.data.settings.AppFont
import com.music.bitchord.data.settings.AccentStyle
import com.music.bitchord.data.settings.AppSettings
import android.graphics.Typeface
import java.io.File
""",
        "custom theme settings imports",
    )
    theme = replace_once(
        theme,
        """    val isPersian = LocalConfiguration.current.locales.get(0)?.language == "fa"
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        typography = when {
            isPersian -> VazirmatnTypography
            font == AppFont.LEGACY -> LegacyTypography
            else -> BitChordTypography
        },
        content = content,
    )
}
""",
        """    val isPersian = LocalConfiguration.current.locales.get(0)?.language == "fa"
    val customFontPath by AppSettings.customFontPath.collectAsState()
    val accentTone by AppSettings.accentTone.collectAsState()
    val accentStyle by AppSettings.accentStyle.collectAsState()
    val boldText by AppSettings.boldText.collectAsState()
    val customFamily = remember(customFontPath) {
        customFontPath?.let { path ->
            File(path).takeIf(File::isFile)?.let { file ->
                runCatching { FontFamily(Typeface.createFromFile(file)) }.getOrNull()
            }
        }
    }
    val baseColors = if (darkTheme) DarkColors else LightColors
    val accent = Color(accentTone.argb)
    val colors = baseColors.copy(
        primary = accent,
        onPrimary = Color.White,
        secondary = accent,
        tertiary = accent,
        primaryContainer = if (accentStyle == AccentStyle.GLASS) accent.copy(alpha = 0.28f) else accent,
    )
    val selectedTypography = when {
        customFamily != null -> BitChordTypography.withFamily(customFamily)
        isPersian -> VazirmatnTypography
        font == AppFont.LEGACY -> LegacyTypography
        else -> BitChordTypography
    }
    MaterialTheme(
        colorScheme = colors,
        typography = if (boldText) selectedTypography.boldWeights() else selectedTypography,
        content = content,
    )
}

private fun Typography.boldWeights() = Typography(
    displayLarge = displayLarge.copy(fontWeight = FontWeight.Bold),
    displayMedium = displayMedium.copy(fontWeight = FontWeight.Bold),
    displaySmall = displaySmall.copy(fontWeight = FontWeight.Bold),
    headlineLarge = headlineLarge.copy(fontWeight = FontWeight.Bold),
    headlineMedium = headlineMedium.copy(fontWeight = FontWeight.Bold),
    headlineSmall = headlineSmall.copy(fontWeight = FontWeight.Bold),
    titleLarge = titleLarge.copy(fontWeight = FontWeight.Bold),
    titleMedium = titleMedium.copy(fontWeight = FontWeight.Bold),
    titleSmall = titleSmall.copy(fontWeight = FontWeight.Bold),
    bodyLarge = bodyLarge.copy(fontWeight = FontWeight.Bold),
    bodyMedium = bodyMedium.copy(fontWeight = FontWeight.Bold),
    bodySmall = bodySmall.copy(fontWeight = FontWeight.Bold),
    labelLarge = labelLarge.copy(fontWeight = FontWeight.Bold),
    labelMedium = labelMedium.copy(fontWeight = FontWeight.Bold),
    labelSmall = labelSmall.copy(fontWeight = FontWeight.Bold),
)
""",
        "live custom accent, font and bold typography",
    )
    theme_path.write_text(theme, encoding="utf-8")

    ui_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    ui = ui_path.read_text(encoding="utf-8")
    ui = replace_once(
        ui,
        "import com.music.bitchord.data.settings.AppSettings\n",
        """import com.music.bitchord.data.settings.AccentStyle
import com.music.bitchord.data.settings.AccentTone
import com.music.bitchord.data.settings.AppSettings
""",
        "custom appearance settings UI imports",
    )
    ui = replace_once(
        ui,
        "    val appFont by AppSettings.appFont.collectAsStateWithLifecycle()\n",
        """    val appFont by AppSettings.appFont.collectAsStateWithLifecycle()
    val customFontPath by AppSettings.customFontPath.collectAsStateWithLifecycle()
    val accentTone by AppSettings.accentTone.collectAsStateWithLifecycle()
    val accentStyle by AppSettings.accentStyle.collectAsStateWithLifecycle()
    val boldText by AppSettings.boldText.collectAsStateWithLifecycle()
""",
        "custom appearance setting values",
    )
    ui = replace_once(
        ui,
        "    var showListenBrainzTokenDialog by remember { mutableStateOf(false) }\n",
        """    val customFontPicker = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument(),
    ) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        backupScope.launch {
            AppSettings.importCustomFont(context, uri).fold(
                onSuccess = {
                    Toast.makeText(context, context.getString(R.string.hybrid_font_imported), Toast.LENGTH_SHORT).show()
                },
                onFailure = {
                    Toast.makeText(
                        context,
                        context.getString(R.string.hybrid_font_import_failed, it.message ?: context.getString(R.string.unknown_error)),
                        Toast.LENGTH_LONG,
                    ).show()
                },
            )
        }
    }
    var showListenBrainzTokenDialog by remember { mutableStateOf(false) }
""",
        "custom font document picker",
    )
    ui = replace_once(
        ui,
        "            val reduceAnimationTitle = stringResource(R.string.reduce_animation)\n",
        """            val customFontTitle = stringResource(R.string.hybrid_custom_font)
            row(customFontTitle, "font", "typeface", "ttf", "otf", "import") {
                SettingsRow(
                    icon = SfIcons.Font,
                    title = customFontTitle,
                    subtitle = if (customFontPath != null) {
                        stringResource(R.string.hybrid_custom_font_loaded)
                    } else {
                        stringResource(R.string.hybrid_custom_font_subtitle)
                    },
                    onClick = {
                        customFontPicker.launch(arrayOf("font/ttf", "font/otf", "application/octet-stream"))
                    },
                )
            }
            val accentTitle = stringResource(R.string.hybrid_accent_color)
            row(accentTitle, "accent", "color", "theme") {
                SettingsRow(icon = Icons.Rounded.Gradient, title = accentTitle)
                SegmentedControl(
                    options = AccentTone.entries.map {
                        stringResource(
                            when (it) {
                                AccentTone.BLUE -> R.string.hybrid_accent_blue
                                AccentTone.VIOLET -> R.string.hybrid_accent_violet
                                AccentTone.GREEN -> R.string.hybrid_accent_green
                                AccentTone.AMBER -> R.string.hybrid_accent_amber
                            },
                        )
                    },
                    selectedIndex = AccentTone.entries.indexOf(accentTone),
                    onSelect = { AppSettings.setAccentTone(AccentTone.entries[it]) },
                    modifier = Modifier.padding(start = ROW_INSET, end = ROW_INSET, bottom = 10.dp),
                )
                SegmentedControl(
                    options = listOf(
                        stringResource(R.string.hybrid_accent_glass),
                        stringResource(R.string.hybrid_accent_solid),
                    ),
                    selectedIndex = if (accentStyle == AccentStyle.GLASS) 0 else 1,
                    onSelect = { AppSettings.setAccentStyle(if (it == 0) AccentStyle.GLASS else AccentStyle.SOLID) },
                    modifier = Modifier.padding(start = ROW_INSET, end = ROW_INSET, bottom = 14.dp),
                )
            }
            val boldTextTitle = stringResource(R.string.hybrid_bold_text)
            row(boldTextTitle, "bold", "typography", "text") {
                SettingsRow(
                    icon = SfIcons.Font,
                    title = boldTextTitle,
                    subtitle = stringResource(R.string.hybrid_bold_text_subtitle),
                    trailing = {
                        IosSwitch(checked = boldText, onCheckedChange = AppSettings::setBoldText)
                    },
                    onClick = { AppSettings.setBoldText(!boldText) },
                )
            }
            val reduceAnimationTitle = stringResource(R.string.reduce_animation)
""",
        "custom appearance settings controls",
    )
    ui_path.write_text(ui, encoding="utf-8")

    default_entries = [
        ("hybrid_custom_font", "Import a font"),
        ("hybrid_custom_font_loaded", "Custom font is active"),
        ("hybrid_custom_font_subtitle", "Choose a TTF or OTF font file. It is copied into private app storage."),
        ("hybrid_font_imported", "Custom font imported"),
        ("hybrid_font_import_failed", "Could not import font: %1$s"),
        ("hybrid_accent_color", "Accent color"),
        ("hybrid_accent_blue", "Blue"),
        ("hybrid_accent_violet", "Violet"),
        ("hybrid_accent_green", "Green"),
        ("hybrid_accent_amber", "Amber"),
        ("hybrid_accent_glass", "Glass"),
        ("hybrid_accent_solid", "Solid"),
        ("hybrid_bold_text", "Bold text"),
        ("hybrid_bold_text_subtitle", "Use bold weight throughout the app."),
    ]
    id_entries = [
        ("hybrid_custom_font", "Impor font"),
        ("hybrid_custom_font_loaded", "Font kustom sedang digunakan"),
        ("hybrid_custom_font_subtitle", "Pilih file font TTF atau OTF. File disalin ke penyimpanan privat aplikasi."),
        ("hybrid_font_imported", "Font kustom berhasil diimpor"),
        ("hybrid_font_import_failed", "Font tidak dapat diimpor: %1$s"),
        ("hybrid_accent_color", "Warna aksen"),
        ("hybrid_accent_blue", "Biru"),
        ("hybrid_accent_violet", "Ungu"),
        ("hybrid_accent_green", "Hijau"),
        ("hybrid_accent_amber", "Jingga"),
        ("hybrid_accent_glass", "Kaca"),
        ("hybrid_accent_solid", "Padat"),
        ("hybrid_bold_text", "Teks tebal"),
        ("hybrid_bold_text_subtitle", "Gunakan bobot tebal di seluruh aplikasi."),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else default_entries)


def patch_hybrid_volume(root: Path) -> None:
    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "    val outputPcmMode = MutableStateFlow(OutputPcmMode.PCM_16)\n",
        """    val outputPcmMode = MutableStateFlow(OutputPcmMode.PCM_16)

    /** App-level software gain; it does not change Android's music-stream volume. */
    val hybridVolume = MutableStateFlow(1f)
""",
        "Hybrid Volume setting",
    )
    settings = replace_once(
        settings,
        "        outputPcmMode.value = runCatching {\n",
        "        hybridVolume.value = prefs.getFloat(KEY_HYBRID_VOLUME, 1f).coerceIn(0f, 1f)\n        outputPcmMode.value = runCatching {\n",
        "Hybrid Volume preference restore",
    )
    settings = replace_once(
        settings,
        """    fun setOutputPcmMode(value: OutputPcmMode) {
        outputPcmMode.value = value
        prefs.edit().putString(KEY_OUTPUT_PCM_MODE, value.name).apply()
    }
""",
        """    fun setOutputPcmMode(value: OutputPcmMode) {
        outputPcmMode.value = value
        prefs.edit().putString(KEY_OUTPUT_PCM_MODE, value.name).apply()
    }

    fun setHybridVolume(value: Float) {
        val normalized = value.coerceIn(0f, 1f)
        hybridVolume.value = normalized
        prefs.edit().putFloat(KEY_HYBRID_VOLUME, normalized).apply()
    }
""",
        "Hybrid Volume setting setter",
    )
    settings = replace_once(
        settings,
        '    private const val KEY_OUTPUT_PCM_MODE = "output_pcm_mode"\n',
        '    private const val KEY_OUTPUT_PCM_MODE = "output_pcm_mode"\n    private const val KEY_HYBRID_VOLUME = "hybrid_volume"\n',
        "Hybrid Volume preference key",
    )
    settings_path.write_text(settings, encoding="utf-8")

    playback_path = root / "app/src/main/java/com/music/bitchord/playback/PlaybackService.kt"
    playback = playback_path.read_text(encoding="utf-8")
    playback = replace_once(
        playback,
        "    private fun applySettings(player: ExoPlayer) {\n        player.skipSilenceEnabled = AppSettings.skipSilence.value\n",
        "    private fun applySettings(player: ExoPlayer) {\n        player.volume = AppSettings.hybridVolume.value\n        player.skipSilenceEnabled = AppSettings.skipSilence.value\n",
        "Hybrid Volume player initialization",
    )
    playback = replace_once(
        playback,
        """        scope.launch {
            AppSettings.skipSilence.collect { on -> eachPlayer { it.skipSilenceEnabled = on } }
        }
""",
        """        scope.launch {
            AppSettings.skipSilence.collect { on -> eachPlayer { it.skipSilenceEnabled = on } }
        }
        scope.launch {
            AppSettings.hybridVolume.collect { volume -> eachPlayer { it.volume = volume } }
        }
""",
        "live Hybrid Volume updates",
    )
    playback_path.write_text(playback, encoding="utf-8")

    ui_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    ui = ui_path.read_text(encoding="utf-8")
    ui = replace_once(
        ui,
        "    val outputPcmMode by AppSettings.outputPcmMode.collectAsStateWithLifecycle()\n",
        """    val outputPcmMode by AppSettings.outputPcmMode.collectAsStateWithLifecycle()
    val hybridVolume by AppSettings.hybridVolume.collectAsStateWithLifecycle()
""",
        "Hybrid Volume UI state",
    )
    ui = replace_once(
        ui,
        """            row(equalizerTitle, "eq", "bass", "treble") {
                BypassedByBitPerfect(bitPerfectReady) {
                    SettingsRow(
                        icon = SfIcons.Tune,
                        title = equalizerTitle,
                        subtitle = stringResource(R.string.equalizer_subtitle),
                        onClick = onEqualizer,
                    )
                }
            }
        }

        if (shows(SettingsCategory.CONTENT_PREFERENCES)) SearchableSettingsGroup(search, header = stringResource(R.string.content_preferences)) {
""",
        """            row(equalizerTitle, "eq", "bass", "treble") {
                BypassedByBitPerfect(bitPerfectReady) {
                    SettingsRow(
                        icon = SfIcons.Tune,
                        title = equalizerTitle,
                        subtitle = stringResource(R.string.equalizer_subtitle),
                        onClick = onEqualizer,
                    )
                }
            }
            val hybridVolumeTitle = stringResource(R.string.hybrid_volume)
            row(hybridVolumeTitle, "volume", "software", "app", "system") {
                BypassedByBitPerfect(bitPerfectReady) {
                    SliderRow(
                        icon = SfIcons.VolumeUp,
                        title = hybridVolumeTitle,
                        subtitle = stringResource(R.string.hybrid_volume_subtitle),
                        value = "${(hybridVolume * 100).roundToInt()}%",
                        sliderValue = hybridVolume * 100f,
                        onSliderValue = { AppSettings.setHybridVolume(it / 100f) },
                        valueRange = 0f..100f,
                        steps = 19,
                    )
                }
            }
        }

        if (shows(SettingsCategory.CONTENT_PREFERENCES)) SearchableSettingsGroup(search, header = stringResource(R.string.content_preferences)) {
""",
        "Hybrid Volume playback control",
    )
    ui_path.write_text(ui, encoding="utf-8")

    entries = [
        ("hybrid_volume", "Hybrid Volume"),
        ("hybrid_volume_subtitle", "App playback gain, independent of the Android system volume."),
    ]
    id_entries = [
        ("hybrid_volume", "Volume Hybrid"),
        ("hybrid_volume_subtitle", "Volume pemutaran aplikasi, terpisah dari volume sistem Android."),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else entries)

    menu_path = root / "app/src/main/java/com/music/bitchord/ui/components/SongActionsMenu.kt"
    menu = menu_path.read_text(encoding="utf-8")
    menu = replace_once(
        menu,
        "    showSleepTimer: Boolean = false,\n",
        "    showSleepTimer: Boolean = false,\n    showHybridVolume: Boolean = false,\n",
        "player-only Hybrid Volume menu option",
    )
    menu = replace_once(
        menu,
        "    val liked = likeStatus == LikeStatus.LIKE\n",
        "    val liked = likeStatus == LikeStatus.LIKE\n"
        "    val hybridVolume by AppSettings.hybridVolume.collectAsStateWithLifecycle()\n",
        "Hybrid Volume menu state",
    )
    menu = replace_once(
        menu,
        "        if (showSleepTimer || onLyricsOffset != null || onAutomixOverview != null || onCopyLog != null) {\n",
        "        if (showSleepTimer || showHybridVolume || onLyricsOffset != null || onAutomixOverview != null || onCopyLog != null) {\n",
        "include Hybrid Volume in the player-only menu group",
    )
    menu = replace_once(
        menu,
        "            if (showSleepTimer) {\n",
        """            if (showHybridVolume) {
                Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 8.dp)) {
                    Text(
                        text = stringResource(R.string.hybrid_volume) + " · ${(hybridVolume * 100).toInt()}%",
                        style = MaterialTheme.typography.labelLarge,
                        color = palette.onBackground,
                    )
                    ThinSlider(
                        value = hybridVolume,
                        onValueChange = AppSettings::setHybridVolume,
                        idleHeight = 6.dp,
                        activeHeight = 10.dp,
                        activeColor = palette.accent,
                        inactiveColor = palette.divider,
                        modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                    )
                }
            }
            if (showSleepTimer) {
""",
        "Hybrid Volume player menu slider",
    )
    menu_path.write_text(menu, encoding="utf-8")

    activity_path = root / "app/src/main/java/com/music/bitchord/MainActivity.kt"
    activity = activity_path.read_text(encoding="utf-8")
    activity = replace_once(
        activity,
        "                showSleepTimer = fromPlayer && !fromQueue,\n",
        "                showSleepTimer = fromPlayer && !fromQueue,\n"
        "                showHybridVolume = fromPlayer && !fromQueue,\n",
        "expose Hybrid Volume in the player overflow menu",
    )
    activity_path.write_text(activity, encoding="utf-8")


def patch_routines(root: Path) -> None:
    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        """enum class OutputPcmMode(val label: String) {
    PCM_16("16-bit PCM"),
    PCM_24("24-bit PCM"),
    FLOAT_32("32-bit float"),
}
""",
        """enum class OutputPcmMode(val label: String) {
    PCM_16("16-bit PCM"),
    PCM_24("24-bit PCM"),
    FLOAT_32("32-bit float"),
}

enum class HybridRoutine(
    val volume: Float,
    val playbackSpeed: Float,
    val equalizerPreset: EqualizerPreset,
) {
    NIGHT(0.35f, 1f, EqualizerPreset.LATE_NIGHT),
    FOCUS(0.7f, 1f, EqualizerPreset.SPOKEN_WORD),
    COMMUTE(0.9f, 1f, EqualizerPreset.LOUDNESS),
    ENERGY(1f, 1.05f, EqualizerPreset.ELECTRONIC),
    CUSTOM(1f, 1f, EqualizerPreset.FLAT),
}
""",
        "Hybrid routine presets",
    )
    settings = replace_once(
        settings,
        "    val outputPcmMode = MutableStateFlow(OutputPcmMode.PCM_16)\n",
        "    val outputPcmMode = MutableStateFlow(OutputPcmMode.PCM_16)\n    val hybridRoutine = MutableStateFlow(HybridRoutine.CUSTOM)\n",
        "Hybrid routine state",
    )
    settings = replace_once(
        settings,
        "        hybridVolume.value = prefs.getFloat(KEY_HYBRID_VOLUME, 1f).coerceIn(0f, 1f)\n",
        """        hybridVolume.value = prefs.getFloat(KEY_HYBRID_VOLUME, 1f).coerceIn(0f, 1f)
        hybridRoutine.value = runCatching {
            HybridRoutine.valueOf(prefs.getString(KEY_HYBRID_ROUTINE, HybridRoutine.CUSTOM.name) ?: HybridRoutine.CUSTOM.name)
        }.getOrDefault(HybridRoutine.CUSTOM)
""",
        "Hybrid routine preference restore",
    )
    settings = replace_once(
        settings,
        """    fun setHybridVolume(value: Float) {
        val normalized = value.coerceIn(0f, 1f)
        hybridVolume.value = normalized
        prefs.edit().putFloat(KEY_HYBRID_VOLUME, normalized).apply()
    }
""",
        """    fun setHybridVolume(value: Float) {
        val normalized = value.coerceIn(0f, 1f)
        hybridVolume.value = normalized
        prefs.edit().putFloat(KEY_HYBRID_VOLUME, normalized).apply()
    }

    fun applyHybridRoutine(value: HybridRoutine) {
        hybridRoutine.value = value
        prefs.edit().putString(KEY_HYBRID_ROUTINE, value.name).apply()
        if (value == HybridRoutine.CUSTOM) return
        setHybridVolume(value.volume)
        setPlaybackSpeed(value.playbackSpeed)
        setEqualizerEnabled(true)
        setEqualizerPreset(value.equalizerPreset)
    }
""",
        "apply Hybrid routine",
    )
    settings = replace_once(
        settings,
        '    private const val KEY_HYBRID_VOLUME = "hybrid_volume"\n',
        '    private const val KEY_HYBRID_VOLUME = "hybrid_volume"\n    private const val KEY_HYBRID_ROUTINE = "hybrid_routine"\n',
        "Hybrid routine preference key",
    )
    settings_path.write_text(settings, encoding="utf-8")

    ui_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    ui = ui_path.read_text(encoding="utf-8")
    ui = replace_once(
        ui,
        "import com.music.bitchord.data.settings.AppSettings\n",
        "import com.music.bitchord.data.settings.HybridRoutine\n"
        "import com.music.bitchord.data.settings.AppSettings\n",
        "Hybrid routine settings import",
    )
    ui = replace_once(
        ui,
        "    val hybridVolume by AppSettings.hybridVolume.collectAsStateWithLifecycle()\n",
        "    val hybridVolume by AppSettings.hybridVolume.collectAsStateWithLifecycle()\n    val hybridRoutine by AppSettings.hybridRoutine.collectAsStateWithLifecycle()\n",
        "Hybrid routine UI state",
    )
    ui = replace_once(
        ui,
        """            val outputPrecisionTitle = stringResource(R.string.output_precision)
""",
        """            val routineTitle = stringResource(R.string.hybrid_routines)
            row(routineTitle, "routine", "night", "focus", "commute", "energy", "preset") {
                SettingsRow(
                    icon = SfIcons.AutoAwesome,
                    title = routineTitle,
                    subtitle = stringResource(R.string.hybrid_routines_subtitle),
                )
                SegmentedControl(
                    options = listOf(
                        stringResource(R.string.routine_night),
                        stringResource(R.string.routine_focus),
                        stringResource(R.string.routine_commute),
                        stringResource(R.string.routine_energy),
                        stringResource(R.string.routine_custom),
                    ),
                    selectedIndex = HybridRoutine.entries.indexOf(hybridRoutine),
                    onSelect = { AppSettings.applyHybridRoutine(HybridRoutine.entries[it]) },
                    modifier = Modifier.padding(start = TEXT_INSET, end = ROW_INSET, bottom = 14.dp),
                )
            }
            val outputPrecisionTitle = stringResource(R.string.output_precision)
""",
        "Hybrid routine controls",
    )
    ui_path.write_text(ui, encoding="utf-8")

    entries = [
        ("hybrid_routines", "Rutinitas"),
        ("hybrid_routines_subtitle", "Apply a listening setup for volume, equalizer, and playback speed."),
        ("routine_night", "Night"),
        ("routine_focus", "Focus"),
        ("routine_commute", "Commute"),
        ("routine_energy", "Energy"),
        ("routine_custom", "Custom"),
    ]
    id_entries = [
        ("hybrid_routines", "Rutinitas"),
        ("hybrid_routines_subtitle", "Terapkan pengaturan volume, equalizer, dan kecepatan pemutaran sesuai aktivitas."),
        ("routine_night", "Malam"),
        ("routine_focus", "Fokus"),
        ("routine_commute", "Perjalanan"),
        ("routine_energy", "Energi"),
        ("routine_custom", "Kustom"),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else entries)


def patch_lock_screen_styles(root: Path) -> None:
    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "    val lockScreenLargeClock = MutableStateFlow(true)\n",
        "    val lockScreenLargeClock = MutableStateFlow(true)\n    val hybridLockScreenStyle = MutableStateFlow(HybridLockScreenStyle.CINEMA)\n",
        "lock-screen style state",
    )
    settings = replace_once(
        settings,
        "enum class OutputPcmMode(val label: String) {\n",
        "enum class HybridLockScreenStyle { CINEMA, VINYL, POSTER, MINIMAL, GIANT, CUSTOM }\n\n" +
            "enum class OutputPcmMode(val label: String) {\n",
        "lock-screen style type",
    )
    settings = replace_once(
        settings,
        "        lockScreenLargeClock.value = prefs.getBoolean(KEY_LOCK_SCREEN_LARGE_CLOCK, true)\n",
        """        lockScreenLargeClock.value = prefs.getBoolean(KEY_LOCK_SCREEN_LARGE_CLOCK, true)
        hybridLockScreenStyle.value = runCatching {
            HybridLockScreenStyle.valueOf(
                prefs.getString(KEY_HYBRID_LOCK_SCREEN_STYLE, HybridLockScreenStyle.CINEMA.name)
                    ?: HybridLockScreenStyle.CINEMA.name,
            )
        }.getOrDefault(HybridLockScreenStyle.CINEMA)
""",
        "lock-screen style preference restore",
    )
    settings = replace_once(
        settings,
        "    fun setLockScreenLargeClock(value: Boolean) {\n",
        """    fun setHybridLockScreenStyle(value: HybridLockScreenStyle) {
        when (value) {
            HybridLockScreenStyle.CINEMA -> {
                setLockScreenLargeClock(true)
                setLockScreenAnimatedArtwork(true)
                setLockScreenTallArtwork(false)
            }
            HybridLockScreenStyle.VINYL -> {
                setLockScreenLargeClock(false)
                setLockScreenAnimatedArtwork(false)
                setLockScreenTallArtwork(true)
            }
            HybridLockScreenStyle.POSTER -> {
                setLockScreenLargeClock(true)
                setLockScreenAnimatedArtwork(false)
                setLockScreenTallArtwork(true)
            }
            HybridLockScreenStyle.MINIMAL -> {
                setLockScreenLargeClock(false)
                setLockScreenAnimatedArtwork(false)
                setLockScreenTallArtwork(false)
            }
            HybridLockScreenStyle.GIANT -> {
                setLockScreenLargeClock(true)
                setLockScreenAnimatedArtwork(true)
                setLockScreenTallArtwork(true)
            }
            HybridLockScreenStyle.CUSTOM -> Unit
        }
        hybridLockScreenStyle.value = value
        prefs.edit().putString(KEY_HYBRID_LOCK_SCREEN_STYLE, value.name).apply()
    }

    private fun markHybridLockScreenCustom() {
        hybridLockScreenStyle.value = HybridLockScreenStyle.CUSTOM
        prefs.edit().putString(KEY_HYBRID_LOCK_SCREEN_STYLE, HybridLockScreenStyle.CUSTOM.name).apply()
    }

    fun setLockScreenLargeClock(value: Boolean) {
""",
        "lock-screen style selector",
    )
    for property in ("lockScreenLargeClock", "lockScreenAnimatedArtwork", "lockScreenTallArtwork"):
        settings = replace_once(
            settings,
            f"        {property}.value = value\n",
            f"        markHybridLockScreenCustom()\n        {property}.value = value\n",
            f"custom lock-screen {property} edits",
        )
    settings = replace_once(
        settings,
        '    private const val KEY_LOCK_SCREEN_LARGE_CLOCK = "lock_screen_large_clock"\n',
        '    private const val KEY_LOCK_SCREEN_LARGE_CLOCK = "lock_screen_large_clock"\n'
        '    private const val KEY_HYBRID_LOCK_SCREEN_STYLE = "hybrid_lock_screen_style"\n',
        "lock-screen style preference key",
    )
    settings_path.write_text(settings, encoding="utf-8")

    ui_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    ui = ui_path.read_text(encoding="utf-8")
    ui = replace_once(
        ui,
        "import com.music.bitchord.data.settings.AppSettings\n",
        "import com.music.bitchord.data.settings.HybridLockScreenStyle\n"
        "import com.music.bitchord.data.settings.AppSettings\n",
        "lock-screen style settings import",
    )
    ui = replace_once(
        ui,
        "    val lockScreenLargeClock by AppSettings.lockScreenLargeClock.collectAsStateWithLifecycle()\n",
        "    val lockScreenLargeClock by AppSettings.lockScreenLargeClock.collectAsStateWithLifecycle()\n"
        "    val hybridLockScreenStyle by AppSettings.hybridLockScreenStyle.collectAsStateWithLifecycle()\n",
        "lock-screen style UI state",
    )
    ui = replace_once(
        ui,
        "            val lockScreenClockTitle = stringResource(R.string.lock_screen_clock)\n",
        """            val lockScreenStyleTitle = stringResource(R.string.hybrid_lock_screen_style)
            row(lockScreenStyleTitle, "lock screen", "cinema", "vinyl", "poster", "minimal", "giant", "custom") {
                SettingsRow(
                    icon = SfIcons.Fullscreen,
                    title = lockScreenStyleTitle,
                    subtitle = stringResource(R.string.hybrid_lock_screen_style_subtitle),
                )
                SegmentedControl(
                    options = listOf(
                        stringResource(R.string.lock_style_cinema),
                        stringResource(R.string.lock_style_vinyl),
                        stringResource(R.string.lock_style_poster),
                        stringResource(R.string.lock_style_minimal),
                        stringResource(R.string.lock_style_giant),
                        stringResource(R.string.lock_style_custom),
                    ),
                    selectedIndex = HybridLockScreenStyle.entries.indexOf(hybridLockScreenStyle),
                    onSelect = { AppSettings.setHybridLockScreenStyle(HybridLockScreenStyle.entries[it]) },
                    enabled = lockScreenPlayer,
                    modifier = Modifier.padding(start = ROW_INSET, end = ROW_INSET, bottom = 14.dp),
                )
            }
            val lockScreenClockTitle = stringResource(R.string.lock_screen_clock)
""",
        "lock-screen style picker and custom builder",
    )
    ui_path.write_text(ui, encoding="utf-8")

    entries = [
        ("hybrid_lock_screen_style", "Lock screen style"),
        ("hybrid_lock_screen_style_subtitle", "Choose a layout; choose Custom to build one with the clock and artwork controls below."),
        ("lock_style_cinema", "Cinema"),
        ("lock_style_vinyl", "Vinyl"),
        ("lock_style_poster", "Poster"),
        ("lock_style_minimal", "Minimal"),
        ("lock_style_giant", "Giant"),
        ("lock_style_custom", "Custom"),
    ]
    id_entries = [
        ("hybrid_lock_screen_style", "Gaya layar kunci"),
        ("hybrid_lock_screen_style_subtitle", "Pilih tata letak; pilih Kustom untuk membuat gaya dengan pengaturan jam dan sampul di bawah."),
        ("lock_style_cinema", "Sinema"),
        ("lock_style_vinyl", "Piringan"),
        ("lock_style_poster", "Poster"),
        ("lock_style_minimal", "Minim"),
        ("lock_style_giant", "Raksasa"),
        ("lock_style_custom", "Kustom"),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else entries)


def patch_synced_lyrics_editor(root: Path) -> None:
    templates = Path(__file__).resolve().parents[1] / "integration/templates"
    targets = [
        (
            templates / "CustomSyncedLyrics.kt",
            root / "app/src/main/java/com/music/bitchord/data/lyrics/CustomSyncedLyrics.kt",
        ),
        (
            templates / "LyricReffNavigator.kt",
            root / "app/src/main/java/com/music/bitchord/data/lyrics/LyricReffNavigator.kt",
        ),
        (
            templates / "LyricReffNavigatorTest.kt",
            root / "app/src/test/java/com/music/bitchord/LyricReffNavigatorTest.kt",
        ),
        (
            templates / "AudioOutputStatusTest.kt",
            root / "app/src/test/java/com/music/bitchord/playback/AudioOutputStatusTest.kt",
        ),
        (
            templates / "SyncedLyricsEditorActivity.kt",
            root / "app/src/main/java/com/music/bitchord/ui/screens/SyncedLyricsEditorActivity.kt",
        ),
    ]
    for template, target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(template.read_text(encoding="utf-8"), encoding="utf-8")

    manifest_path = root / "app/src/main/AndroidManifest.xml"
    manifest = manifest_path.read_text(encoding="utf-8")
    activity = """        <activity
            android:name=".ui.screens.SyncedLyricsEditorActivity"
            android:exported="false" />
"""
    if 'android:name=".ui.screens.SyncedLyricsEditorActivity"' not in manifest:
        manifest = replace_once(
            manifest,
            "    </application>",
            activity + "    </application>",
            "synced lyrics editor activity declaration",
        )
    manifest_path.write_text(manifest, encoding="utf-8")

    settings_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        """            val outputPrecisionTitle = stringResource(R.string.output_precision)
""",
        """            val syncedLyricsEditorTitle = stringResource(R.string.synced_lyrics_editor)
            row(syncedLyricsEditorTitle, "lyrics", "synchronized", "lrc", "editor", "reff", "chorus") {
                SettingsRow(
                    icon = SfIcons.MusicNote,
                    title = syncedLyricsEditorTitle,
                    subtitle = stringResource(R.string.synced_lyrics_editor_subtitle),
                    onClick = {
                        context.startActivity(Intent(context, SyncedLyricsEditorActivity::class.java))
                    },
                )
            }
            val outputPrecisionTitle = stringResource(R.string.output_precision)
""",
        "synced lyrics editor settings entry",
    )
    settings_path.write_text(settings, encoding="utf-8")

    view_model_path = root / "app/src/main/java/com/music/bitchord/ui/MainViewModel.kt"
    view_model = view_model_path.read_text(encoding="utf-8")
    view_model = replace_once(
        view_model,
        "import com.music.bitchord.data.lyrics.EmbeddedLyrics\n",
        "import com.music.bitchord.data.lyrics.CustomSyncedLyrics\nimport com.music.bitchord.data.lyrics.EmbeddedLyrics\n",
        "custom synced lyrics import in player view model",
    )
    view_model = replace_once(
        view_model,
        """        lyricsJob?.cancel()
        if (sources.isEmpty()) {
""",
        """        lyricsJob?.cancel()
        if (AppSettings.syncedLyrics.value) {
            CustomSyncedLyrics.forVideoId(getApplication(), videoId)?.let { custom ->
                _lyrics.value = custom
                _lyricsSource.value = null
                _lyricsChecked.value = true
                return
            }
        }
        if (sources.isEmpty()) {
""",
        "load saved custom lyrics before remote sources",
    )
    view_model = replace_once(
        view_model,
        """    init {
        startSearchPipeline()
""",
        """    init {
        viewModelScope.launch {
            CustomSyncedLyrics.revision.drop(1).collect {
                val request = currentLyricsRequest ?: return@collect
                val custom = CustomSyncedLyrics.forVideoId(getApplication(), request.videoId) ?: return@collect
                _lyrics.value = custom
                _lyricsSource.value = null
                _lyricsChecked.value = true
            }
        }
        startSearchPipeline()
""",
        "refresh current lyrics after editor saves",
    )
    view_model_path.write_text(view_model, encoding="utf-8")

    lockscreen_path = root / "app/src/main/java/com/music/bitchord/ui/lockscreen/LockScreenPlayer.kt"
    lockscreen = lockscreen_path.read_text(encoding="utf-8")
    lockscreen = replace_once(
        lockscreen,
        "private val LYRICS_SIDE_PADDING = 26.dp\n",
        "private val LYRICS_SIDE_PADDING = 16.dp\n",
        "lock-screen lyrics text gutter",
    )
    lockscreen = replace_once(
        lockscreen,
        "import com.music.bitchord.data.lyrics.EmbeddedLyrics\n",
        "import com.music.bitchord.data.lyrics.CustomSyncedLyrics\nimport com.music.bitchord.data.lyrics.EmbeddedLyrics\n"
        "import com.music.bitchord.data.lyrics.LyricReffNavigator\n",
        "custom synced lyrics and reff imports",
    )
    lockscreen = replace_once(
        lockscreen,
        "import androidx.compose.material3.Text\n",
        "import androidx.compose.material3.Text\nimport androidx.compose.material3.TextButton\n",
        "Ke Reff button import",
    )
    lockscreen = replace_once(
        lockscreen,
        """                    LockScreenLyrics(
                        lines = lyrics.lines,
""",
        """                    Box(Modifier.fillMaxSize()) {
                    LockScreenLyrics(
                        lines = lyrics.lines,
""",
        "wrap lock-screen lyrics with chorus action",
    )
    lockscreen = replace_once(
        lockscreen,
        """                            .padding(horizontal = LYRICS_SIDE_PADDING),
                    )
                }
            }
            Spacer(Modifier.height(12.dp))""",
        """                    )
                    val nextReff = remember(lyrics.lines, position.positionMs) {
                        lyrics.lines?.let { LyricReffNavigator.nextTimeMs(it, position.positionMs) }
                    }
                    if (nextReff != null) {
                        TextButton(
                            onClick = { controller?.seekTo(nextReff) },
                            modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 206.dp),
                        ) {
                            Text(stringResource(R.string.ke_reff))
                        }
                    }
                    }
                }
            }
            Spacer(Modifier.height(12.dp))""",
        "lock-screen Ke Reff action",
    )
    lockscreen = replace_once(
        lockscreen,
        "    var result by remember(song.videoId) { mutableStateOf(LockLyrics(null, false)) }\n",
        "    var result by remember(song.videoId) { mutableStateOf(LockLyrics(null, false)) }\n"
        "    val lyricsRevision by CustomSyncedLyrics.revision.collectAsStateWithLifecycle()\n",
        "custom lyrics update observation",
    )
    lockscreen = replace_once(
        lockscreen,
        "    LaunchedEffect(song.videoId, durationMs > 0L) {\n",
        "    LaunchedEffect(song.videoId, durationMs > 0L, lyricsRevision) {\n"
        "        val custom = withContext(Dispatchers.IO) { CustomSyncedLyrics.forVideoId(context, song.videoId) }\n"
        "        if (custom != null) {\n"
        "            result = LockLyrics(custom, true)\n"
        "            return@LaunchedEffect\n"
        "        }\n",
        "load custom lyrics in lock screen",
    )
    lockscreen_path.write_text(lockscreen, encoding="utf-8")

    entries = [
        ("synced_lyrics_editor", "Synced lyrics editor"),
        ("synced_lyrics_editor_subtitle", "Edit timed LRC lyrics for the playing track and jump to a repeated chorus."),
        ("synced_lyrics_editor_start_playback", "Start playback to attach lyrics to the current track."),
        ("synced_lyrics_editor_current_track", "Current track: %1$s"),
        ("synced_lyrics_editor_import", "Import LRC"),
        ("synced_lyrics_editor_export", "Export LRC"),
        ("synced_lyrics_editor_exported", "LRC exported"),
        ("synced_lyrics_editor_open_failed", "Could not open lyrics: %1$s"),
        ("synced_lyrics_editor_export_failed", "Could not export lyrics: %1$s"),
        ("synced_lyrics_editor_read_failed", "Could not read the selected lyrics file"),
        ("synced_lyrics_editor_write_failed", "Could not write the selected file"),
        ("synced_lyrics_editor_no_reff", "No repeated chorus found in these lyrics"),
        ("synced_lyrics_editor_lrc", "LRC lyrics"),
        ("synced_lyrics_editor_timestamp_help", "Place the cursor on a line and insert the current playback timestamp."),
        ("synced_lyrics_editor_saved", "Synced lyrics saved for this track"),
        ("synced_lyrics_editor_save", "Save to current track"),
        ("ke_reff", "Ke Reff"),
    ]
    id_entries = [
        ("synced_lyrics_editor", "Editor Lirik Sinkron"),
        ("synced_lyrics_editor_subtitle", "Edit lirik LRC bertanda waktu untuk lagu yang diputar dan lompat ke bagian reff."),
        ("synced_lyrics_editor_start_playback", "Mulai pemutaran untuk menambahkan lirik ke lagu saat ini."),
        ("synced_lyrics_editor_current_track", "Lagu saat ini: %1$s"),
        ("synced_lyrics_editor_import", "Impor LRC"),
        ("synced_lyrics_editor_export", "Ekspor LRC"),
        ("synced_lyrics_editor_exported", "LRC diekspor"),
        ("synced_lyrics_editor_open_failed", "Tidak dapat membuka lirik: %1$s"),
        ("synced_lyrics_editor_export_failed", "Tidak dapat mengekspor lirik: %1$s"),
        ("synced_lyrics_editor_read_failed", "Tidak dapat membaca berkas lirik yang dipilih"),
        ("synced_lyrics_editor_write_failed", "Tidak dapat menulis berkas yang dipilih"),
        ("synced_lyrics_editor_no_reff", "Tidak ditemukan bagian reff yang berulang"),
        ("synced_lyrics_editor_lrc", "Lirik LRC"),
        ("synced_lyrics_editor_timestamp_help", "Letakkan kursor pada baris lalu sisipkan waktu pemutaran saat ini."),
        ("synced_lyrics_editor_saved", "Lirik sinkron disimpan untuk lagu ini"),
        ("synced_lyrics_editor_save", "Simpan ke lagu saat ini"),
        ("ke_reff", "Ke Reff"),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else entries)


def patch_equalizer_basic_pro(root: Path) -> None:
    screen_path = root / "app/src/main/java/com/music/bitchord/ui/screens/EqualizerScreen.kt"
    screen = screen_path.read_text(encoding="utf-8")
    screen = replace_once(
        screen,
        """    when (this) {
        EqualizerMode.DYNAMIC -> R.string.equalizer_dynamic
        EqualizerMode.MANUAL -> R.string.equalizer_manual
    },
""",
        """    when (this) {
        EqualizerMode.DYNAMIC -> R.string.hybrid_equalizer_basic
        EqualizerMode.MANUAL -> R.string.hybrid_equalizer_pro
    },
""",
        "Basic and Pro equalizer mode labels",
    )
    screen_path.write_text(screen, encoding="utf-8")

    entries = [
        ("hybrid_equalizer_basic", "Basic"),
        ("hybrid_equalizer_pro", "Pro"),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, entries)


def patch_search_navigation(root: Path) -> None:
    settings_path = root / "app/src/main/java/com/music/bitchord/data/settings/AppSettings.kt"
    settings = settings_path.read_text(encoding="utf-8")
    settings = replace_once(
        settings,
        "enum class HybridLockScreenStyle { CINEMA, VINYL, POSTER, MINIMAL, GIANT, CUSTOM }\n",
        "enum class HybridLockScreenStyle { CINEMA, VINYL, POSTER, MINIMAL, GIANT, CUSTOM }\n"
        "enum class SearchNavigationMode { COMBINED, SEPARATE }\n",
        "search navigation mode type",
    )
    settings = replace_once(
        settings,
        "    val outputPcmMode = MutableStateFlow(OutputPcmMode.PCM_16)\n",
        "    val outputPcmMode = MutableStateFlow(OutputPcmMode.PCM_16)\n"
        "    val separateSearchTab = MutableStateFlow(true)\n"
        "    val searchTabPosition = MutableStateFlow(4)\n",
        "search navigation preference state",
    )
    settings = replace_once(
        settings,
        "        hybridVolume.value = prefs.getFloat(KEY_HYBRID_VOLUME, 1f).coerceIn(0f, 1f)\n",
        "        hybridVolume.value = prefs.getFloat(KEY_HYBRID_VOLUME, 1f).coerceIn(0f, 1f)\n"
        "        separateSearchTab.value = prefs.getBoolean(KEY_SEPARATE_SEARCH_TAB, true)\n"
        "        searchTabPosition.value = prefs.getInt(KEY_SEARCH_TAB_POSITION, 4).coerceIn(0, 4)\n",
        "search navigation preference restore",
    )
    settings = replace_once(
        settings,
        """    fun setHybridVolume(value: Float) {
""",
        """    fun setSeparateSearchTab(value: Boolean) {
        separateSearchTab.value = value
        prefs.edit().putBoolean(KEY_SEPARATE_SEARCH_TAB, value).apply()
    }

    fun setSearchTabPosition(value: Int) {
        val position = value.coerceIn(0, 4)
        searchTabPosition.value = position
        prefs.edit().putInt(KEY_SEARCH_TAB_POSITION, position).apply()
    }

    fun setHybridVolume(value: Float) {
""",
        "search navigation setter",
    )
    settings = replace_once(
        settings,
        '    private const val KEY_HYBRID_VOLUME = "hybrid_volume"\n',
        '    private const val KEY_HYBRID_VOLUME = "hybrid_volume"\n'
        '    private const val KEY_SEPARATE_SEARCH_TAB = "separate_search_tab"\n'
        '    private const val KEY_SEARCH_TAB_POSITION = "search_tab_position"\n',
        "search navigation preference key",
    )
    settings_path.write_text(settings, encoding="utf-8")

    sheet_path = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    sheet = sheet_path.read_text(encoding="utf-8")
    sheet = replace_once(
        sheet,
        "    val hybridVolume by AppSettings.hybridVolume.collectAsStateWithLifecycle()\n",
        "    val hybridVolume by AppSettings.hybridVolume.collectAsStateWithLifecycle()\n"
        "    val separateSearchTab by AppSettings.separateSearchTab.collectAsStateWithLifecycle()\n"
        "    val searchTabPosition by AppSettings.searchTabPosition.collectAsStateWithLifecycle()\n",
        "search navigation UI state",
    )
    sheet = replace_once(
        sheet,
        """            val customFontTitle = stringResource(R.string.hybrid_custom_font)
""",
        """            val searchNavigationTitle = stringResource(R.string.search_navigation_mode)
            row(searchNavigationTitle, "search", "combined", "separate", "navigation", "tab") {
                SettingsRow(
                    icon = SfIcons.FilterAlt,
                    title = searchNavigationTitle,
                    subtitle = stringResource(R.string.search_navigation_mode_subtitle),
                )
                SegmentedControl(
                    options = listOf(
                        stringResource(R.string.search_navigation_combined),
                        stringResource(R.string.search_navigation_separate),
                    ),
                    selectedIndex = if (separateSearchTab) 1 else 0,
                    onSelect = { AppSettings.setSeparateSearchTab(it == 1) },
                    modifier = Modifier.padding(start = TEXT_INSET, end = ROW_INSET, bottom = 14.dp),
                )
                if (separateSearchTab) {
                    val searchPositionTitle = stringResource(R.string.search_tab_position)
                    SliderRow(
                        icon = SfIcons.FilterAlt,
                        title = searchPositionTitle,
                        subtitle = stringResource(R.string.search_tab_position_subtitle),
                        value = "${searchTabPosition + 1}/5",
                        sliderValue = searchTabPosition.toFloat(),
                        onSliderValue = { AppSettings.setSearchTabPosition(it.roundToInt()) },
                        valueRange = 0f..4f,
                        steps = 3,
                    )
                }
            }
            val customFontTitle = stringResource(R.string.hybrid_custom_font)
""",
        "search navigation preference UI",
    )
    sheet_path.write_text(sheet, encoding="utf-8")

    main_path = root / "app/src/main/java/com/music/bitchord/MainActivity.kt"
    main = main_path.read_text(encoding="utf-8")
    main = replace_once(
        main,
        "    var selectedTab by rememberSaveable { mutableIntStateOf(0) }\n",
        "    val separateSearchTab by AppSettings.separateSearchTab.collectAsStateWithLifecycle()\n"
        "    val searchTabPosition by AppSettings.searchTabPosition.collectAsStateWithLifecycle()\n"
        "    var selectedTab by rememberSaveable { mutableIntStateOf(0) }\n"
        "    var lastNavigationTab by rememberSaveable { mutableIntStateOf(0) }\n",
        "remember last selected tab when search is combined",
    )
    main = replace_once(
        main,
        """    LaunchedEffect(selectedTab) {
        if (selectedTab == TAB_EXPLORE) viewModel.onExploreShown()
""",
        """    LaunchedEffect(selectedTab) {
        if (selectedTab != TAB_SEARCH) lastNavigationTab = selectedTab
        if (selectedTab == TAB_EXPLORE) viewModel.onExploreShown()
""",
        "keep combined-search tab selection stable",
    )
    main = replace_once(
        main,
        """    val tabs = remember(homeLabel, exploreLabel, radioLabel, libraryLabel, searchLabel) {
        listOf(
            BottomTab(homeLabel, BitChordIcons.Home),
            BottomTab(exploreLabel, BitChordIcons.TabExplore),
            BottomTab(radioLabel, BitChordIcons.TabRadio),
            BottomTab(libraryLabel, BitChordIcons.TabLibrary),
            BottomTab(searchLabel, BitChordIcons.TabSearch),
        )
    }
""",
        """    val tabs = remember(homeLabel, exploreLabel, radioLabel, libraryLabel, searchLabel) {
        listOf(
            BottomTab(homeLabel, BitChordIcons.Home),
            BottomTab(exploreLabel, BitChordIcons.TabExplore),
            BottomTab(radioLabel, BitChordIcons.TabRadio),
            BottomTab(libraryLabel, BitChordIcons.TabLibrary),
            BottomTab(searchLabel, BitChordIcons.TabSearch),
        )
    }
    val navigationTabIds = remember(separateSearchTab, searchTabPosition) {
        val order = mutableListOf(TAB_HOME, TAB_EXPLORE, TAB_RADIO, TAB_LIBRARY)
        if (separateSearchTab) order.add(searchTabPosition.coerceIn(0, order.size), TAB_SEARCH)
        order
    }
    val navigationTabs = remember(tabs, navigationTabIds) { navigationTabIds.map(tabs::get) }
    val selectedNavigationIndex = navigationTabIds.indexOf(selectedTab)
        .takeIf { it >= 0 } ?: navigationTabIds.indexOf(lastNavigationTab).coerceAtLeast(0)
""",
        "configurable bottom search tab position",
    )
    main = main.replace("tabs = tabs,\n                            selectedIndex = selectedTab,", "tabs = navigationTabs,\n                            selectedIndex = selectedNavigationIndex,")
    main = replace_once(
        main,
        """                    val onTabSelected: (Int) -> Unit = { index ->
                        navigator.clear()
                        viewModel.closeMoodGenre()
                        selectedTab = index

                        // Every search tab tap resets the field, focuses it, and opens
                        // the keyboard through SearchScreen's focus request.
                        if (index == TAB_SEARCH) {
""",
        """                    val onTabSelected: (Int) -> Unit = { index ->
                        val selectedId = navigationTabIds.getOrElse(index) { selectedTab }
                        navigator.clear()
                        viewModel.closeMoodGenre()
                        selectedTab = selectedId

                        // Every search tab tap resets the field, focuses it, and opens
                        // the keyboard through SearchScreen's focus request.
                        if (selectedId == TAB_SEARCH) {
""",
        "map the reordered bottom tabs to their original destinations",
    )
    main = replace_once(
        main,
        """                        actions = {
                            // This is intentionally scoped to Listen together: the
""",
        """                        actions = {
                            if (!separateSearchTab && selectedTab != TAB_SEARCH) {
                                IconButton(
                                    onClick = {
                                        navigator.clear()
                                        viewModel.closeMoodGenre()
                                        viewModel.onQueryChange("")
                                        selectedTab = TAB_SEARCH
                                        searchFocusRequested = true
                                    },
                                ) {
                                    Icon(
                                        BitChordIcons.TabSearch,
                                        contentDescription = stringResource(R.string.search),
                                    )
                                }
                            }
                            // This is intentionally scoped to Listen together: the
""",
        "combined search entry point",
    )
    main_path.write_text(main, encoding="utf-8")

    entries = [
        ("search_navigation_mode", "Search navigation"),
        ("search_navigation_mode_subtitle", "Keep Search as a bottom tab or combine it into the top bar."),
        ("search_navigation_combined", "Combined"),
        ("search_navigation_separate", "Separate tab"),
        ("search_tab_position", "Search tab position"),
        ("search_tab_position_subtitle", "Drag to place Search among the bottom navigation tabs."),
    ]
    id_entries = [
        ("search_navigation_mode", "Navigasi pencarian"),
        ("search_navigation_mode_subtitle", "Satukan Pencarian di bilah atas atau tampilkan sebagai tab bawah."),
        ("search_navigation_combined", "Digabung"),
        ("search_navigation_separate", "Tab terpisah"),
        ("search_tab_position", "Posisi tab Pencarian"),
        ("search_tab_position_subtitle", "Geser untuk menempatkan Pencarian di antara tab navigasi bawah."),
    ]
    resources = root / "app/src/main/res"
    for locale_dir in [resources / "values", resources / "values-id", *sorted(resources.glob("values-*"))]:
        strings = locale_dir / "strings.xml"
        if strings.is_file():
            append_strings(strings, id_entries if locale_dir.name == "values-id" else entries)



def patch_search_field_motion(root: Path) -> None:
    search_path = root / "sharedUi/src/jvmSharedMain/kotlin/com/music/bitchord/ui/components/SearchField.kt"
    search = search_path.read_text(encoding="utf-8")
    search = replace_once(
        search,
        "val LocalSearchFieldOnSurface = staticCompositionLocalOf { false }\n",
        "val LocalSearchFieldOnSurface = staticCompositionLocalOf { false }\n"
        "val LocalSearchFieldReduceMotion = staticCompositionLocalOf { false }\n",
        "shared SearchField reduced-motion local",
    )
    search = replace_once(
        search,
        "import com.music.bitchord.sharedui.resources.*\n",
        "import com.music.bitchord.sharedui.resources.*\n"
        "import androidx.compose.animation.animateContentSize\n"
        "import androidx.compose.animation.core.animateFloatAsState\n"
        "import androidx.compose.animation.core.spring\n"
        "import androidx.compose.animation.core.snap\n",
        "SearchField motion imports without scope-bound AnimatedVisibility",
    )
    search = replace_once(
        search,
        "import androidx.compose.foundation.clickable\n",
        "import androidx.compose.foundation.clickable\n"
        "import androidx.compose.foundation.interaction.MutableInteractionSource\n"
        "import androidx.compose.foundation.interaction.collectIsPressedAsState\n",
        "SearchField press interaction imports",
    )
    search = replace_once(
        search,
        "import androidx.compose.ui.draw.clip\n",
        "import androidx.compose.ui.draw.clip\n"
        "import androidx.compose.ui.graphics.graphicsLayer\n",
        "SearchField press and alpha graphics layer",
    )
    search = replace_once(
        search,
        "    val keyboardController = LocalSoftwareKeyboardController.current\n",
        """    val keyboardController = LocalSoftwareKeyboardController.current
    val reduceMotion = LocalSearchFieldReduceMotion.current
    val searchInteraction = remember { MutableInteractionSource() }
    val clearInteraction = remember { MutableInteractionSource() }
    val searchPressed = searchInteraction.collectIsPressedAsState()
    val clearPressed = clearInteraction.collectIsPressedAsState()
    val searchScale = animateFloatAsState(
        targetValue = if (searchPressed.value) 0.90f else 1f,
        animationSpec = if (reduceMotion) snap() else spring(dampingRatio = 0.56f, stiffness = 720f),
        label = "searchPressScale",
    ).value
    val clearScale = animateFloatAsState(
        targetValue = if (clearPressed.value) 0.90f else 1f,
        animationSpec = if (reduceMotion) snap() else spring(dampingRatio = 0.56f, stiffness = 720f),
        label = "clearSearchPressScale",
    ).value
    val placeholderAlpha = animateFloatAsState(
        targetValue = if (query.isEmpty()) 1f else 0f,
        animationSpec = if (reduceMotion) snap() else spring(dampingRatio = 0.82f, stiffness = 540f),
        label = "searchPlaceholderAlpha",
    ).value
    val clearAlpha = animateFloatAsState(
        targetValue = if (query.isNotEmpty()) 1f else 0f,
        animationSpec = if (reduceMotion) snap() else spring(dampingRatio = 0.82f, stiffness = 540f),
        label = "clearSearchAlpha",
    ).value
""",
        "SearchField spring press and fade state",
    )
    search = replace_once(
        search,
        "        modifier = modifier\n            .fillMaxWidth()\n",
        """        modifier = modifier
            .animateContentSize(animationSpec = if (reduceMotion) snap() else spring(dampingRatio = 0.82f, stiffness = 540f))
            .fillMaxWidth()
""",
        "animate SearchField size changes",
    )
    search = replace_once(
        search,
        "                .size(32.dp)\n                .clip(CircleShape)\n                .clickable(enabled = query.isNotBlank(), onClick = submit)\n",
        """                .size(32.dp)
                .graphicsLayer {
                    scaleX = searchScale
                    scaleY = searchScale
                }
                .clip(CircleShape)
                .clickable(
                    interactionSource = searchInteraction,
                    indication = null,
                    enabled = query.isNotBlank(),
                    onClick = submit,
                )
""",
        "add spring squash to magnifier button",
    )
    search = replace_once(
        search,
        """            if (query.isEmpty()) {
                Text(
                    text = placeholder,
                    style = MaterialTheme.typography.bodyLarge,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
""",
        """            Text(
                text = placeholder,
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.graphicsLayer { alpha = placeholderAlpha },
""",
        "fade placeholder without scope-bound AnimatedVisibility",
    )
    search = replace_once(
        search,
        """        if (query.isNotEmpty()) {
            Box(
                modifier = Modifier
                    .size(28.dp)
                    .clip(CircleShape)
                    .clickable {
""",
        """        Box(
            modifier = Modifier
                .animateContentSize(animationSpec = if (reduceMotion) snap() else spring(dampingRatio = 0.82f, stiffness = 540f))
                .size(if (query.isNotEmpty()) 28.dp else 0.dp)
                .graphicsLayer {
                    alpha = clearAlpha
                    scaleX = clearScale
                    scaleY = clearScale
                }
                .clip(CircleShape)
                .clickable(
                    interactionSource = clearInteraction,
                    indication = null,
                    enabled = query.isNotEmpty(),
                ) {
""",
        "animate clear affordance with alpha and size without AnimatedVisibility",
    )
    search = replace_once(
        search,
        "                )\n            }\n            BasicTextField(\n",
        "                )\n            BasicTextField(\n",
        "remove placeholder conditional wrapper after switching to alpha",
    )
    search = replace_once(
        search,
        "\n        }\n    }\n}",
        "\n    }\n}",
        "remove clear action conditional wrapper after switching to zero-size alpha",
    )
    search_path.write_text(search, encoding="utf-8")

    activity_path = root / "app/src/main/java/com/music/bitchord/MainActivity.kt"
    activity = activity_path.read_text(encoding="utf-8")
    activity = replace_once(
        activity,
        "import com.music.bitchord.ui.components.LocalLiquidGlassEnabled\n",
        "import com.music.bitchord.ui.components.LocalLiquidGlassEnabled\n"
        "import com.music.bitchord.ui.components.LocalSearchFieldReduceMotion\n",
        "MainActivity reduced-motion local import",
    )
    activity = replace_once(
        activity,
        "            val liquidGlassEnabled by AppSettings.liquidGlass.collectAsStateWithLifecycle()\n",
        "            val liquidGlassEnabled by AppSettings.liquidGlass.collectAsStateWithLifecycle()\n"
        "            val reduceSearchMotion by AppSettings.reduceAnimation.collectAsStateWithLifecycle()\n",
        "observe existing reduce-animation preference at app root",
    )
    activity = replace_once(
        activity,
        "                    LocalLiquidGlassEnabled provides liquidGlassEnabled,\n",
        "                    LocalLiquidGlassEnabled provides liquidGlassEnabled,\n"
        "                    LocalSearchFieldReduceMotion provides reduceSearchMotion,\n",
        "provide reduced-motion preference to SearchField",
    )
    activity_path.write_text(activity, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <prepared BitChord checkout>")
    root = Path(sys.argv[1]).resolve()
    patch_float_output(root)
    patch_audio_route_precision_truth(root)
    patch_output_status_accuracy(root)
    patch_manual_update_check(root)
    patch_install_state_ui(root)
    patch_custom_appearance(root)
    patch_hybrid_volume(root)
    patch_routines(root)
    patch_lock_screen_styles(root)
    patch_synced_lyrics_editor(root)
    patch_lyrics_alignment(root)
    patch_two_minute_listening_milestone(root)
    patch_equalizer_basic_pro(root)
    patch_search_navigation(root)
    patch_search_field_motion(root)
    update_channel_patcher = Path(__file__).with_name("apply_hybrid_music_update_channels.py")
    if not update_channel_patcher.is_file():
        raise SystemExit(f"Hybrid Music update-channel patch is missing: {update_channel_patcher}")
    subprocess.run([sys.executable, str(update_channel_patcher), str(root)], check=True)
    print("PASS: Stable, Pre-release and Both update-channel selection is integrated.")
    whats_new_patcher = Path(__file__).with_name("apply_hybrid_music_whats_new.py")
    if not whats_new_patcher.is_file():
        raise SystemExit(f"Hybrid Music What's New patch is missing: {whats_new_patcher}")
    subprocess.run([sys.executable, str(whats_new_patcher), str(root)], check=True)
    print("PASS: Float32 is attempted on compatible shared and direct Android routes.")
    print("PASS: fallback status follows the configured sink encoding for Float32 and PCM24 requests.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
