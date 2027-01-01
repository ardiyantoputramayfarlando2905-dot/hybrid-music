package com.music.bitchord.data.stats

import java.time.DayOfWeek
import java.time.LocalDate
import java.time.ZoneId
import java.time.temporal.ChronoUnit
import java.time.temporal.TemporalAdjusters

/** A streak computed from days with at least ten minutes of audible listening. */
data class ListeningStreak(
    val currentDays: Int,
    val longestDays: Int,
    /** Current local-calendar-day listening accumulated by the playback recorder. */
    val today: LocalDate,
    val todayListenedMs: Long,
    /** A Sunday-first, complete calendar grid covering the last 35 days and the current week. */
    val recentDays: List<LocalDate>,
    /** Days in [recentDays] that met the daily listening threshold. */
    val recentActiveDays: Set<LocalDate>,
)

internal fun qualifiesForDailyStreak(listenedMs: Long): Boolean =
    listenedMs >= ListeningStats.MIN_STREAK_LISTENING_MS

internal fun calculateListeningStreak(
    activeDays: Set<LocalDate>,
    today: LocalDate,
    todayListenedMs: Long = 0L,
): ListeningStreak {
    val validDays = activeDays.filterTo(HashSet()) { !it.isAfter(today) }
    val currentAnchor = if (today in validDays) today else today.minusDays(1)
    var current = 0
    var cursor = currentAnchor
    while (cursor in validDays) {
        current++
        cursor = cursor.minusDays(1)
    }

    var longest = 0
    var run = 0
    var previous: LocalDate? = null
    validDays.sorted().forEach { day ->
        run = if (previous?.plusDays(1) == day) run + 1 else 1
        longest = maxOf(longest, run)
        previous = day
    }

    // Align the first day to Sunday so the visible month-style grid has stable columns.
    val firstVisible = today.minusDays(34)
        .with(TemporalAdjusters.previousOrSame(DayOfWeek.SUNDAY))
    val lastVisible = today.with(TemporalAdjusters.nextOrSame(DayOfWeek.SATURDAY))
    val dayCount = ChronoUnit.DAYS.between(firstVisible, lastVisible).toInt() + 1
    val recent = (0 until dayCount).map { firstVisible.plusDays(it.toLong()) }
    return ListeningStreak(
        currentDays = current,
        longestDays = longest,
        today = today,
        todayListenedMs = todayListenedMs.coerceAtLeast(0L),
        recentDays = recent,
        recentActiveDays = recent.filterTo(HashSet()) { it in validDays },
    )
}

/** Same device-local calendar used by ListeningStats' persisted month buckets. */
internal fun todayInListeningTimeZone(): LocalDate =
    LocalDate.now(ZoneId.systemDefault())
