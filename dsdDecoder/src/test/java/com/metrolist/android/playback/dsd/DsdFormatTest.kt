package com.metrolist.android.playback.dsd

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

class DsdFormatTest {
    @Test
    fun dsd64ConvertsTo176Point4KhzPcmTimeline() {
        val format = DsdFormat(
            container = DsdContainer.DFF,
            bitRate = 2_822_400,
            channels = 2,
            sampleCount = 2_822_400L,
            dataOffset = 128L,
            dataBytes = 705_600L,
        )

        assertEquals(16, format.decimation)
        assertEquals(176_400, format.pcmRate)
        assertEquals(176_400L, format.pcmFrames)
        assertEquals(1_000_000L, format.durationUs)
        assertEquals(88_200L, format.seekFrame(500_000L))
        assertEquals(176_400L, format.seekFrame(1_000_000L))
        assertEquals(130L, format.position(1L))
    }

    @Test
    fun filterIsNormalizedForEachSupportedRate() {
        for (rate in DsdFormat.supportedBitRates) {
            val format = DsdFormat(
                container = DsdContainer.DFF,
                bitRate = rate,
                channels = 2,
                sampleCount = rate.toLong(),
                dataOffset = 12L,
                dataBytes = rate.toLong() / 4,
            )
            val taps = DsdFilter.coefficients(format)
            assertEquals(format.filterTaps, taps.size)
            assertTrue(abs(taps.sum() - 1.0) < 1e-8)
        }
    }

    @Test
    fun dsfPositionsAdvanceByInterleavedBlocks() {
        val format = DsdFormat(
            container = DsdContainer.DSF,
            bitRate = 2_822_400,
            channels = 2,
            sampleCount = 2_822_400L,
            dataOffset = 80L,
            dataBytes = 712_704L,
        )
        assertEquals(80L, format.position(0L))
        assertEquals(8_272L, format.position(4_096L))
    }
}
