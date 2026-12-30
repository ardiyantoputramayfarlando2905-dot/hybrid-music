package com.music.bitchord.data.stats

import java.time.LocalDate

/** A streak computed from days with at least one minute of audible listening. */
data class ListeningStreak(
    val currentDays: Int,
    val longestDays: Int,
    /** The seven most recent calendar days, oldest first, used by the Replay grid. */
    val recentDays: List<LocalDate>,
    /** Days in [recentDays] that met the daily listening threshold. */
    val recentActiveDays: Set<LocalDate>,
)

internal fun calculateListeningStreak(
    activeDays: Set<LocalDate>,
    today: LocalDate,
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

    val recent = (6L downTo 0L).map { today.minusDays(it) }
    return ListeningStreak(
        currentDays = current,
        longestDays = longest,
        recentDays = recent,
        recentActiveDays = recent.filterTo(HashSet()) { it in validDays },
    )
}
