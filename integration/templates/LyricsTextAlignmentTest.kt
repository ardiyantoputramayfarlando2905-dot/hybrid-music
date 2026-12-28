package com.music.bitchord.ui.player

import com.music.bitchord.data.lyrics.LyricAlignment
import org.junit.Assert.assertEquals
import org.junit.Test

class LyricsTextAlignmentTest {
    @Test
    fun selectedAlignmentAppliesToSingleVoiceSongs() {
        assertEquals(
            LyricsTextAlignment.CENTER,
            effectiveLyricsTextAlignment(
                LyricsTextAlignment.CENTER,
                duet = false,
                lineAlignment = LyricAlignment.Start,
            ),
        )
    }

    @Test
    fun duetVoicesKeepTheirAutomaticOpposingSides() {
        assertEquals(
            LyricsTextAlignment.LEFT,
            effectiveLyricsTextAlignment(
                LyricsTextAlignment.CENTER,
                duet = true,
                lineAlignment = LyricAlignment.Start,
            ),
        )
        assertEquals(
            LyricsTextAlignment.RIGHT,
            effectiveLyricsTextAlignment(
                LyricsTextAlignment.LEFT,
                duet = true,
                lineAlignment = LyricAlignment.End,
            ),
        )
    }
}
