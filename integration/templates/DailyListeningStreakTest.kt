package com.music.bitchord.data.stats

import java.time.DayOfWeek
import java.time.LocalDate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DailyListeningStreakTest {
    private fun daysEnding(today: LocalDate, count: Int, daysAgo: Long): Set<LocalDate> =
        (0 until count).map { index ->
            today.minusDays(daysAgo + (count - index - 1).toLong())
        }.toSet()

    @Test
    fun keepsYesterdayStreakAliveBeforeTodaysFirstListen() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(daysEnding(today, 2, 1), today)
        assertEquals(2, result.currentDays)
        assertEquals(StreakFireState.ACTIVE, result.fireState)
        assertFalse(today in result.recentActiveDays)
        assertTrue(today.minusDays(1) in result.recentActiveDays)
    }

    @Test
    fun resetsAfterMissedDayAndIgnoresFutureDates() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(
            setOf(today.minusDays(5), today.minusDays(4), today.minusDays(2), today.plusDays(1)),
            today,
        )
        assertEquals(3, result.currentDays)
        assertEquals(3, result.longestDays)
        assertEquals(StreakFireState.ACTIVE, result.fireState)
        assertFalse(today.plusDays(1) in result.recentActiveDays)
    }

    @Test
    fun todaysListenExtendsCurrentStreak() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(setOf(today.minusDays(1), today), today)
        assertEquals(2, result.currentDays)
        assertEquals(StreakFireState.ACTIVE, result.fireState)
    }

    @Test
    fun calendarIsSundayFirstAndIncludesToday() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(setOf(today), today)
        assertEquals(DayOfWeek.SUNDAY, result.recentDays.first().dayOfWeek)
        assertTrue(today in result.recentDays)
        assertEquals(0, result.recentDays.size % 7)
        assertTrue(result.recentDays.size >= 35)
    }

    @Test
    fun dailyGoalRequiresAtLeastTenMinutes() {
        assertFalse(qualifiesForDailyStreak(599_999L))
        assertTrue(qualifiesForDailyStreak(600_000L))
        assertTrue(qualifiesForDailyStreak(600_001L))
    }

    @Test
    fun returnsTodaysAccumulatedListeningForHomeProgress() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(emptySet(), today, todayListenedMs = 9 * 60_000L)
        assertEquals(today, result.today)
        assertEquals(9 * 60_000L, result.todayListenedMs)
        assertEquals(0, result.currentDays)
        assertEquals(StreakFireState.NO_STREAK, result.fireState)
    }

    @Test
    fun turnsToAshOnThirdInactiveCalendarDayAndKeepsPreviousCount() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(daysEnding(today, 5, 3), today)
        assertEquals(3L, result.inactiveDays)
        assertEquals(StreakFireState.ASH, result.fireState)
        assertEquals(5, result.currentDays)
    }

    @Test
    fun fireRemainsRecoverableThroughSixthInactiveCalendarDay() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(daysEnding(today, 5, 6), today)
        assertEquals(StreakFireState.ASH, result.fireState)
        assertEquals(6L, result.inactiveDays)
        assertEquals(5, result.currentDays)
    }

    @Test
    fun tenMinuteRecoveryRestoresFireAndPreservesPriorStreakCount() {
        val today = LocalDate.of(2027, 1, 2)
        val recoveredDays = daysEnding(today, 5, 5) + today
        val result = calculateListeningStreak(recoveredDays, today, 600_000L)
        assertEquals(StreakFireState.ACTIVE, result.fireState)
        assertEquals(6, result.currentDays)
        assertEquals(0L, result.inactiveDays)
        assertTrue(today in result.recentActiveDays)
    }

    @Test
    fun resetsOnSeventhInactiveCalendarDay() {
        val today = LocalDate.of(2027, 1, 2)
        val result = calculateListeningStreak(daysEnding(today, 5, 7), today)
        assertEquals(StreakFireState.RESET, result.fireState)
        assertEquals(7L, result.inactiveDays)
        assertEquals(0, result.currentDays)
        assertEquals(5, result.longestDays)
    }

    @Test
    fun listeningAfterFullResetStartsFromOne() {
        val today = LocalDate.of(2027, 1, 2)
        val prior = daysEnding(today, 5, 8)
        val result = calculateListeningStreak(prior + today, today, 600_000L)
        assertEquals(StreakFireState.ACTIVE, result.fireState)
        assertEquals(1, result.currentDays)
        assertEquals(5, result.longestDays)
    }
}
