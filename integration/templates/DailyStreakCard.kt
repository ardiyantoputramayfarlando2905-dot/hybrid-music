package com.music.bitchord.ui.replay

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.music.bitchord.data.settings.AppSettings
import com.music.bitchord.data.stats.ListeningStreak
import com.music.bitchord.data.stats.StreakFireState
import com.music.bitchord.ui.screens.StreakFireGlyph
import java.time.DayOfWeek
import java.time.format.TextStyle
import java.util.Locale

@Composable
internal fun DailyStreakCard(streak: ListeningStreak, dark: Boolean) {
    val foreground = if (dark) Color.White else Color.Black
    val active = MaterialTheme.colorScheme.primary
    val isIndonesian = Locale.getDefault().language == "id"
    val streakLabel = if (isIndonesian) "hari beruntun" else "day streak"
    val bestLabel = if (isIndonesian) "Terbaik" else "Best"
    val today = streak.today
    val goalReachedToday = today in streak.recentActiveDays
    val fireAnimationEnabled by AppSettings.dailyStreakFireAnimation.collectAsStateWithLifecycle()
    val reduceMotion by AppSettings.reduceAnimation.collectAsStateWithLifecycle()
    val statusText = when (streak.fireState) {
        StreakFireState.NO_STREAK -> if (isIndonesian) "Dengarkan 10 menit untuk menyalakan api pertamamu." else "Listen for 10 minutes to start your first streak."
        StreakFireState.ACTIVE -> if (goalReachedToday) {
            if (isIndonesian) "Target mendengarkan hari ini tercapai" else "Today's listening goal reached"
        } else {
            if (isIndonesian) "Dengarkan 10 menit untuk menjaga api tetap menyala" else "Listen for 10 minutes to keep the fire alive"
        }
        StreakFireState.ASH -> if (isIndonesian) {
            "Api menjadi abu. Dengarkan 10 menit untuk memulihkan streak."
        } else {
            "Your fire is ash. Listen for 10 minutes to recover your streak."
        }
        StreakFireState.RESET -> if (isIndonesian) {
            "Streak dimulai kembali setelah melewati batas pemulihan."
        } else {
            "Your streak has reset after the recovery window."
        }
    }
    val weekDays = listOf(
        DayOfWeek.SUNDAY,
        DayOfWeek.MONDAY,
        DayOfWeek.TUESDAY,
        DayOfWeek.WEDNESDAY,
        DayOfWeek.THURSDAY,
        DayOfWeek.FRIDAY,
        DayOfWeek.SATURDAY,
    )

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 20.dp, vertical = 8.dp)
            .background(foreground.copy(alpha = 0.06f), RoundedCornerShape(20.dp))
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            StreakFireGlyph(
                fireState = streak.fireState.name,
                animationEnabled = fireAnimationEnabled && !reduceMotion,
                modifier = Modifier.size(28.dp),
            )
            Text(
                text = "${streak.currentDays}  $streakLabel",
                style = MaterialTheme.typography.titleMedium,
                color = foreground,
                modifier = Modifier.weight(1f),
            )
            Text(
                text = "$bestLabel ${streak.longestDays}",
                style = MaterialTheme.typography.labelMedium,
                color = foreground.copy(alpha = 0.65f),
            )
        }
        Text(
            text = statusText,
            style = MaterialTheme.typography.bodySmall,
            color = foreground.copy(alpha = 0.70f),
        )
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            weekDays.forEach { day ->
                Text(
                    text = day.getDisplayName(TextStyle.NARROW, Locale.getDefault()),
                    style = MaterialTheme.typography.labelSmall,
                    color = foreground.copy(alpha = 0.55f),
                    modifier = Modifier.size(24.dp),
                    textAlign = TextAlign.Center,
                )
            }
        }
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            streak.recentDays.chunked(7).forEach { week ->
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    week.forEach { day ->
                        val isFuture = day.isAfter(today)
                        val isActive = day in streak.recentActiveDays
                        Box(
                            modifier = Modifier
                                .size(24.dp)
                                .background(
                                    when {
                                        isFuture -> Color.Transparent
                                        isActive -> active
                                        else -> foreground.copy(alpha = 0.10f)
                                    },
                                    CircleShape,
                                ),
                            contentAlignment = Alignment.Center,
                        ) {
                            if (!isFuture) {
                                Text(
                                    text = day.dayOfMonth.toString(),
                                    style = MaterialTheme.typography.labelSmall,
                                    color = if (isActive) MaterialTheme.colorScheme.onPrimary else foreground.copy(alpha = 0.72f),
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
