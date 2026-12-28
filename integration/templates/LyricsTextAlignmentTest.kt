package com.music.bitchord.ui.player

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LyricsTextAlignmentTest {
    @Test
    fun singleVoiceUsesItsScriptDirectionAutomatically() {
        assertFalse(alignsRight("Hello from Hybrid Music", alignEnd = false, laneLocked = false))
        assertTrue(alignsRight("مرحبا", alignEnd = false, laneLocked = false))
    }

    @Test
    fun duetVoicesKeepTheirProviderAssignedPhysicalLanes() {
        // A duet's lane wins over the script direction, so one voice cannot
        // jump across the panel merely because its text uses a RTL script.
        assertFalse(alignsRight("مرحبا", alignEnd = false, laneLocked = true))
        assertTrue(alignsRight("Hello", alignEnd = true, laneLocked = true))
    }
}
