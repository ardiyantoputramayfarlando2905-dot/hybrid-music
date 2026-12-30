package com.music.bitchord.data.stats

import java.time.DayOfWeek
import java.time.LocalDate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DailyListeningStreakTest {
    @Test
    fun keepsYesterdayStreakAliveBeforeTodaysFirstListen() {
        val today = LocalDate.of(2026, 12, 30)
        val result = calculateListeningStreak(
            setOf(today.minusDays(2), today.minusDays(1)),
            today,
        )
        assertEquals(2, result.currentDays)
        assertEquals(2, result.longestDays)
        assertFalse(today in result.recentActiveDays)
        assertTrue(today.minusDays(1) in result.recentActiveDays)
    }

    @Test
    fun resetsAfterMissedDayAndIgnoresFutureDates() {
        val today = LocalDate.of(2026, 12, 30)
        val result = calculateListeningStreak(
            setOf(today.minusDays(5), today.minusDays(4), today.minusDays(2), today.plusDays(1)),
            today,
        )
        assertEquals(0, result.currentDays)
        assertEquals(2, result.longestDays)
        assertFalse(today.plusDays(1) in result.recentActiveDays)
    }

    @Test
    fun todaysListenExtendsCurrentStreak() {
        val today = LocalDate.of(2026, 12, 30)
        val result = calculateListeningStreak(setOf(today.minusDays(1), today), today)
        assertEquals(2, result.currentDays)
    }

    @Test
    fun calendarIsSundayFirstAndIncludesToday() {
        val today = LocalDate.of(2026, 12, 30)
        val result = calculateListeningStreak(setOf(today), today)
        assertEquals(DayOfWeek.SUNDAY, result.recentDays.first().dayOfWeek)
        assertTrue(today in result.recentDays)
        assertEquals(0, result.recentDays.size % 7)
        assertTrue(result.recentDays.size >= 35)
    }

    @Test
    fun dailyGoalRequiresAtLeastSixtySeconds() {
        assertFalse(qualifiesForDailyStreak(59_999L))
        assertTrue(qualifiesForDailyStreak(60_000L))
        assertTrue(qualifiesForDailyStreak(60_001L))
    }
}
