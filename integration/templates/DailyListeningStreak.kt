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
    val today: LocalDate,
    val todayListenedMs: Long,
    val recentDays: List<LocalDate>,
    val recentActiveDays: Set<LocalDate>,
    val fireState: StreakFireState,
    val inactiveDays: Long,
)

/** Local-date lifecycle: active on gaps 0–2, ash on 3–6, reset from 7. */
enum class StreakFireState {
    NO_STREAK,
    ACTIVE,
    ASH,
    RESET,
}

internal fun qualifiesForDailyStreak(listenedMs: Long): Boolean =
    listenedMs >= ListeningStats.MIN_STREAK_LISTENING_MS

internal fun calculateListeningStreak(
    activeDays: Set<LocalDate>,
    today: LocalDate,
    todayListenedMs: Long = 0L,
): ListeningStreak {
    val validDays = activeDays.filterTo(sortedSetOf()) { !it.isAfter(today) }
    val lastQualifiedDay = validDays.lastOrNull()
    val inactiveDays = lastQualifiedDay
        ?.let { ChronoUnit.DAYS.between(it, today).coerceAtLeast(0L) }
        ?: 0L

    val fireState = when {
        lastQualifiedDay == null -> StreakFireState.NO_STREAK
        inactiveDays >= 7L -> StreakFireState.RESET
        inactiveDays >= 3L -> StreakFireState.ASH
        else -> StreakFireState.ACTIVE
    }

    // Preserve the existing count during the day-3 to day-6 recovery window.
    // A successful 10-minute recovery adds today's qualified day. A gap of
    // seven calendar days or more starts a new count while best remains intact.
    var run = 0
    var longest = 0
    var previous: LocalDate? = null
    validDays.forEach { day ->
        val gap = previous?.let { ChronoUnit.DAYS.between(it, day) } ?: Long.MAX_VALUE
        run = if (previous == null || gap >= 7L) 1 else run + 1
        longest = maxOf(longest, run)
        previous = day
    }
    val current = if (fireState == StreakFireState.RESET || fireState == StreakFireState.NO_STREAK) 0 else run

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
        fireState = fireState,
        inactiveDays = inactiveDays,
    )
}

/** Same device-local calendar used by ListeningStats' persisted month buckets. */
internal fun todayInListeningTimeZone(): LocalDate =
    LocalDate.now(ZoneId.systemDefault())
