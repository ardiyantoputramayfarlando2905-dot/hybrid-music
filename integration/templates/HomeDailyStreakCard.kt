package com.music.bitchord.ui.screens

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.LocalFireDepartment
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.format.TextStyle
import java.util.Locale

/** Immutable bridge from the app's persisted listening ledger to shared Home UI. */
data class HomeDailyStreakState(
    val currentDays: Int,
    val longestDays: Int,
    val today: LocalDate,
    val todayListenedMs: Long,
    val dailyGoalMs: Long,
    val recentDays: List<LocalDate>,
    val recentActiveDays: Set<LocalDate>,
)

@Composable
fun HomeDailyStreakCard(
    state: HomeDailyStreakState,
    modifier: Modifier = Modifier,
) {
    val locale = Locale.getDefault()
    val isIndonesian = locale.language == "id"
    val ink = MaterialTheme.colorScheme.onSurface
    val accent = MaterialTheme.colorScheme.primary
    val cardShape = RoundedCornerShape(22.dp)
    val goalMs = state.dailyGoalMs.coerceAtLeast(1L)
    val progress = (state.todayListenedMs.coerceAtLeast(0L).toFloat() / goalMs).coerceIn(0f, 1f)
    val animatedProgress by animateFloatAsState(
        targetValue = progress,
        animationSpec = spring(dampingRatio = 0.88f, stiffness = 360f),
        label = "homeDailyStreakProgress",
    )
    val goalReached = progress >= 1f
    val goalMinutes = (state.dailyGoalMs / 60_000L).coerceAtLeast(1L)
    val listenedMinutes = state.todayListenedMs.coerceAtLeast(0L) / 60_000L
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
        modifier = modifier
            .fillMaxWidth()
            .clip(cardShape)
            .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.42f))
            .border(1.dp, ink.copy(alpha = 0.07f), cardShape)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(
                imageVector = Icons.Rounded.LocalFireDepartment,
                contentDescription = null,
                tint = accent,
            )
            Column(
                modifier = Modifier.weight(1f).padding(start = 9.dp),
                verticalArrangement = Arrangement.spacedBy(1.dp),
            ) {
                Text(
                    text = "Daily Streak",
                    style = MaterialTheme.typography.labelLarge,
                    color = ink.copy(alpha = 0.72f),
                )
                Text(
                    text = if (isIndonesian) "${state.currentDays} hari beruntun" else "${state.currentDays} day streak",
                    style = MaterialTheme.typography.titleLarge,
                    color = ink,
                )
            }
            Column(horizontalAlignment = Alignment.End) {
                Text(
                    text = if (isIndonesian) "TERBAIK" else "BEST",
                    style = MaterialTheme.typography.labelSmall,
                    color = ink.copy(alpha = 0.55f),
                )
                Text(
                    text = state.longestDays.toString(),
                    style = MaterialTheme.typography.titleMedium,
                    color = ink,
                )
            }
        }

        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                text = if (isIndonesian) "Progres hari ini" else "Today's progress",
                style = MaterialTheme.typography.labelMedium,
                color = ink.copy(alpha = 0.72f),
                modifier = Modifier.weight(1f),
            )
            Text(
                text = if (isIndonesian) "${listenedMinutes} / ${goalMinutes} menit" else "${listenedMinutes} / ${goalMinutes} min",
                style = MaterialTheme.typography.labelMedium,
                color = if (goalReached) accent else ink,
            )
        }
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(6.dp)
                .clip(CircleShape)
                .background(ink.copy(alpha = 0.09f)),
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth(animatedProgress)
                    .fillMaxHeight()
                    .background(accent, CircleShape),
            )
        }
        Text(
            text = when {
                goalReached && isIndonesian -> "Target harian tercapai"
                goalReached -> "Daily listening goal reached"
                isIndonesian -> "Dengarkan musik untuk membangun streak"
                else -> "Listen to music to build your streak"
            },
            style = MaterialTheme.typography.bodySmall,
            color = if (goalReached) accent else ink.copy(alpha = 0.62f),
        )

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            weekDays.forEach { day ->
                Text(
                    text = day.getDisplayName(TextStyle.NARROW, locale),
                    modifier = Modifier.weight(1f),
                    style = MaterialTheme.typography.labelSmall,
                    color = ink.copy(alpha = 0.52f),
                    textAlign = TextAlign.Center,
                )
            }
        }
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            state.recentDays.chunked(7).forEach { week ->
                Row(modifier = Modifier.fillMaxWidth()) {
                    week.forEach { day ->
                        val isFuture = day.isAfter(state.today)
                        val isActive = day in state.recentActiveDays
                        val fill = when {
                            isFuture -> Color.Transparent
                            isActive -> accent
                            day == state.today -> accent.copy(alpha = 0.18f)
                            else -> ink.copy(alpha = 0.055f)
                        }
                        Box(
                            modifier = Modifier
                                .weight(1f)
                                .aspectRatio(1f)
                                .padding(2.dp)
                                .clip(CircleShape)
                                .background(fill),
                            contentAlignment = Alignment.Center,
                        ) {
                            if (!isFuture) {
                                Text(
                                    text = day.dayOfMonth.toString(),
                                    style = MaterialTheme.typography.labelSmall.copy(fontSize = 10.sp),
                                    color = if (isActive) MaterialTheme.colorScheme.onPrimary else ink.copy(alpha = 0.78f),
                                    textAlign = TextAlign.Center,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
