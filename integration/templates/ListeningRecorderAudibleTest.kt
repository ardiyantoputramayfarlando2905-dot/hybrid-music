package com.music.bitchord.data.stats

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ListeningRecorderAudibleTest {
    @Test
    fun pausedOrBufferingPlaybackDoesNotCount() {
        assertFalse(ListeningRecorder.shouldRecordAudiblePlayback(isPlaying = false, outputVolume = 1f))
    }

    @Test
    fun mutedOutputDoesNotCount() {
        assertFalse(ListeningRecorder.shouldRecordAudiblePlayback(isPlaying = true, outputVolume = 0f))
        assertFalse(ListeningRecorder.shouldRecordAudiblePlayback(isPlaying = true, outputVolume = 0.0005f))
    }

    @Test
    fun activeNonMutedPlaybackCounts() {
        assertTrue(ListeningRecorder.shouldRecordAudiblePlayback(isPlaying = true, outputVolume = 0.5f))
        assertTrue(ListeningRecorder.shouldRecordAudiblePlayback(isPlaying = true, outputVolume = 1f))
    }

    @Test
    fun systemMutedOutputDoesNotCount() {
        assertFalse(
            ListeningRecorder.shouldRecordAudiblePlayback(
                isPlaying = true,
                outputVolume = 1f,
                systemOutputAudible = false,
            ),
        )
    }

    @Test
    fun invalidVolumeDoesNotCount() {
        assertFalse(ListeningRecorder.shouldRecordAudiblePlayback(isPlaying = true, outputVolume = Float.NaN))
    }
}
