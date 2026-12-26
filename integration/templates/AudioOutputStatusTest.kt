package com.music.bitchord.playback

import android.media.AudioFormat
import com.music.bitchord.data.settings.OutputPcmMode
import org.junit.Assert.assertEquals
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
            assertTrue(status.floatFallback)
            assertEquals("16-bit fallback", AudioOutputStatus.encodingLabel(status))
            assertEquals("Active AudioTrack is PCM16 although Float32 was requested", status.fallbackDetail)
        } finally {
            AudioOutputStatus.current.value = previous
        }
    }
}
