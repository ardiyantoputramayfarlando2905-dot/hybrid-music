package com.music.bitchord

import com.music.bitchord.data.lyrics.LyricLine
import com.music.bitchord.data.lyrics.LyricReffNavigator
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class LyricReffNavigatorTest {
    @Test
    fun markedReffJumpsToTheNextMarkedLine() {
        val lines = listOf(
            LyricLine(1_000L, "Verse"),
            LyricLine(5_000L, "[Reff]"),
            LyricLine(8_000L, "Another Reff"),
        )

        assertEquals(5_000L, LyricReffNavigator.nextTimeMs(lines, 2_000L))
    }

    @Test
    fun repeatedTwoLineSequenceIsUsedWhenThereIsNoMarker() {
        val lines = listOf(
            LyricLine(1_000L, "Verse one"),
            LyricLine(2_000L, "Verse two"),
            LyricLine(3_000L, "Bridge"),
            LyricLine(5_000L, "Verse one"),
            LyricLine(6_000L, "Verse two"),
        )

        assertEquals(5_000L, LyricReffNavigator.nextTimeMs(lines, 3_000L))
    }

    @Test
    fun noFutureRepeatedSectionReturnsNull() {
        assertNull(
            LyricReffNavigator.nextTimeMs(
                listOf(LyricLine(1_000L, "Only once")),
                0L,
            ),
        )
    }
}
