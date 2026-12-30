package com.music.bitchord.playback

import android.media.AudioFormat
import com.music.bitchord.data.settings.OutputPcmMode
import com.music.bitchord.playback.audio.FallbackReason
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AudioOutputStatusTest {
    @Test
    fun unmeasuredFloatRequestIsNotReportedAsActiveFloatOutput() {
        val label = AudioOutputStatus.encodingLabel(
            AudioOutputStatus.Snapshot(requestedPcmMode = OutputPcmMode.FLOAT_32),
        )

        assertEquals("32-bit float requested; actual output not confirmed", label)
    }

    @Test
    fun configuredPcm16IsReportedAsFallbackWhenFloatWasRequested() {
        val previous = AudioOutputStatus.current.value
        try {
            AudioOutputStatus.current.value = AudioOutputStatus.Snapshot(
                requestedPcmMode = OutputPcmMode.FLOAT_32,
            )
            AudioOutputStatus.publishAudioTrack(
                encoding = AudioFormat.ENCODING_PCM_16BIT,
                sampleRateHz = 48_000,
            )

            val status = AudioOutputStatus.current.value
            assertTrue(status.precisionFallback)
            assertEquals("16-bit PCM fallback", AudioOutputStatus.encodingLabel(status))
            assertEquals("Active AudioTrack is 16-bit PCM although 32-bit float was requested", status.fallbackDetail)
        } finally {
            AudioOutputStatus.current.value = previous
        }
    }

    @Test
    fun configuredPcm16IsReportedAsFallbackWhenPcm24WasRequested() {
        val previous = AudioOutputStatus.current.value
        try {
            AudioOutputStatus.current.value = AudioOutputStatus.Snapshot(
                requestedPcmMode = OutputPcmMode.PCM_24,
            )
            AudioOutputStatus.publishAudioTrack(
                encoding = AudioFormat.ENCODING_PCM_16BIT,
                sampleRateHz = 48_000,
            )

            val status = AudioOutputStatus.current.value
            assertTrue(status.precisionFallback)
            assertEquals("16-bit PCM fallback", AudioOutputStatus.encodingLabel(status))
            assertTrue(status.fallbackDetail!!.contains("24-bit PCM was requested"))
        } finally {
            AudioOutputStatus.current.value = previous
        }
    }

    @Test
    fun configuredFloatIsReportedAsFallbackWhenPcm24WasRequested() {
        val previous = AudioOutputStatus.current.value
        try {
            AudioOutputStatus.current.value = AudioOutputStatus.Snapshot(
                requestedPcmMode = OutputPcmMode.PCM_24,
            )
            AudioOutputStatus.publishAudioTrack(
                encoding = AudioFormat.ENCODING_PCM_FLOAT,
                sampleRateHz = 48_000,
            )

            val status = AudioOutputStatus.current.value
            assertTrue(status.precisionFallback)
            assertEquals(FallbackReason.ROUTE_LIMITATION, status.fallbackReason)
            assertEquals("32-bit float fallback", AudioOutputStatus.encodingLabel(status))
        } finally {
            AudioOutputStatus.current.value = previous
        }
    }

    @Test
    fun successfulAudioTrackConfigurationClearsStaleFallbackStatus() {
        val previous = AudioOutputStatus.current.value
        try {
            AudioOutputStatus.current.value = AudioOutputStatus.Snapshot(
                requestedPcmMode = OutputPcmMode.FLOAT_32,
                precisionFallback = true,
                fallbackReason = FallbackReason.ROUTE_LIMITATION,
                fallbackDetail = "Previous route used PCM16",
            )
            AudioOutputStatus.publishAudioTrack(
                encoding = AudioFormat.ENCODING_PCM_FLOAT,
                sampleRateHz = 48_000,
            )

            val status = AudioOutputStatus.current.value
            assertFalse(status.precisionFallback)
            assertEquals(FallbackReason.NONE, status.fallbackReason)
            assertNull(status.fallbackDetail)
            assertEquals("32-bit float", AudioOutputStatus.encodingLabel(status))
        } finally {
            AudioOutputStatus.current.value = previous
        }
    }
}
