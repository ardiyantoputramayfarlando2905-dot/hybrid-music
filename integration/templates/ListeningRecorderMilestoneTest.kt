package com.music.bitchord.data.stats

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ListeningRecorderMilestoneTest {
    @Test
    fun milestoneActivatesAtTwoMinutesOfAudiblePlayback() {
        assertFalse(ListeningRecorder.hasReachedTwoMinuteMilestone(119_999L))
        assertTrue(ListeningRecorder.hasReachedTwoMinuteMilestone(120_000L))
        assertTrue(ListeningRecorder.hasReachedTwoMinuteMilestone(120_001L))
    }
}
