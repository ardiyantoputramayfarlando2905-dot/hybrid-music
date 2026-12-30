package com.music.bitchord.playback.audio

import android.media.AudioFormat
import com.music.bitchord.data.settings.OutputPcmMode
import com.music.bitchord.playback.AudioRouting
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class OutputRoutePrecisionTest {
    private val highResolutionSource = SourceDescriptor(
        encoding = "FLAC",
        sampleRateHz = 96_000,
        channelCount = 2,
        bitDepth = 24,
    )

    private fun directPcm24Only() = DirectAudioProbe.DirectSupport(
        isDirectSupported = true,
        isOffloadSupported = false,
        supportsFloat = false,
        supportsPcm24 = true,
        supportsPcm16 = true,
        description = "PCM24 and PCM16 direct profiles advertised",
    )

    @Test
    fun normalUsbAudioTrackNeverSelectsPackedPcm24FromDirectProfile() {
        val result = OutputNegotiator.negotiate(
            source = highResolutionSource,
            decoderName = "test.flac.decoder",
            sampleRateHz = 96_000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.USB,
            deviceName = "USB DAC",
            advertisedEncodings = listOf(
                AudioFormat.ENCODING_PCM_24BIT_PACKED,
                AudioFormat.ENCODING_PCM_16BIT,
            ),
            advertisedSampleRates = listOf(96_000),
            requestedMode = OutputPcmMode.PCM_24,
            directSupport = directPcm24Only(),
            delegateSupportsPcm24 = true,
        )
        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
        assertFalse(result.output.isDirect && result.output.encoding == PcmEncoding.PCM_24BIT_PACKED)
        assertEquals(FallbackReason.ROUTE_LIMITATION, result.output.fallbackReason)
    }

    @Test
    fun normalAudioTrackNeverSelectsPackedPcm24FromSharedRouteAdvertisement() {
        val result = OutputNegotiator.negotiate(
            source = highResolutionSource,
            decoderName = "test.flac.decoder",
            sampleRateHz = 96_000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.WIRED,
            deviceName = "Wired output",
            advertisedEncodings = listOf(
                AudioFormat.ENCODING_PCM_24BIT_PACKED,
                AudioFormat.ENCODING_PCM_16BIT,
            ),
            advertisedSampleRates = listOf(48_000),
            requestedMode = OutputPcmMode.PCM_24,
        )
        assertEquals(PcmEncoding.PCM_16BIT, result.output.encoding)
        assertEquals(FallbackReason.ROUTE_LIMITATION, result.output.fallbackReason)
        assertFalse(result.output.fallbackDetail.isNullOrBlank())
    }

    @Test
    fun explicitFloatRequestUsesOnlyNegotiatedFloatOrTruthfulFallback() {
        val supported = OutputNegotiator.negotiate(
            source = highResolutionSource,
            decoderName = "test.flac.decoder",
            sampleRateHz = 96_000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.USB,
            deviceName = "USB DAC",
            advertisedEncodings = listOf(AudioFormat.ENCODING_PCM_FLOAT),
            advertisedSampleRates = listOf(96_000),
            requestedMode = OutputPcmMode.FLOAT_32,
            directSupport = DirectAudioProbe.DirectSupport(
                isDirectSupported = true,
                isOffloadSupported = false,
                supportsFloat = true,
                supportsPcm24 = true,
                supportsPcm16 = true,
                description = "Float32 direct profile advertised",
            ),
        )
        assertEquals(PcmEncoding.PCM_FLOAT, supported.output.encoding)
        assertEquals(FallbackReason.NONE, supported.output.fallbackReason)
    }

    @Test
    fun highBitBluetoothTelemetryCannotOverrideExplicitPcm16OrPcm24Request() {
        val telemetry = com.music.bitchord.playback.audio.bluetooth.BluetoothTelemetry(
            isConnected = true,
            isAuthoritative = true,
            bitDepth = 24,
        )
        val pcm16 = OutputNegotiator.negotiate(
            source = highResolutionSource,
            decoderName = "test.flac.decoder",
            sampleRateHz = 96_000,
            channelCount = 2,
            routeKind = AudioRouting.Kind.BLUETOOTH,
            deviceName = "Bluetooth",
            advertisedEncodings = listOf(AudioFormat.ENCODING_PCM_16BIT),
            advertisedSampleRates = listOf(48_000),
            requestedMode = OutputPcmMode.PCM_16,
            bluetoothTelemetry = telemetry,
        )
        assertEquals(PcmEncoding.PCM_16BIT, pcm16.output.encoding)
        assertTrue(pcm16.output.fallbackReason == FallbackReason.USER_PREFERENCE)
    }
}
