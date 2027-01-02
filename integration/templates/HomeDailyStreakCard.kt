package com.music.bitchord.ui.screens

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.snap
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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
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

data class HomeDailyStreakState(
    val currentDays: Int,
    val longestDays: Int,
    val today: LocalDate,
    val todayListenedMs: Long,
    val dailyGoalMs: Long,
    val recentDays: List<LocalDate>,
    val recentActiveDays: Set<LocalDate>,
    val fireState: String,
    val inactiveDays: Long,
)

@Composable
fun HomeDailyStreakCard(
    state: HomeDailyStreakState,
    modifier: Modifier = Modifier,
    fireAnimationEnabled: Boolean = true,
    reduceMotion: Boolean = false,
    onFireAnimationChanged: (Boolean) -> Unit = {},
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
        animationSpec = if (reduceMotion) snap() else spring(dampingRatio = 0.88f, stiffness = 360f),
        label = "homeDailyStreakProgress",
    )
    val goalReached = progress >= 1f
    val goalMinutes = (state.dailyGoalMs / 60_000L).coerceAtLeast(1L)
    val listenedMinutes = state.todayListenedMs.coerceAtLeast(0L) / 60_000L
    val recoveryDaysRemaining = (7L - state.inactiveDays).coerceAtLeast(0L)
    val statusMessage = when (state.fireState) {
        "NO_STREAK" -> if (isIndonesian) "Dengarkan 10 menit untuk menyalakan api pertamamu." else "Listen for 10 minutes to start your first streak."
        "ASH" -> if (isIndonesian) {
            "Api menjadi abu. Dengarkan 10 menit untuk memulihkan streak ($recoveryDaysRemaining hari tersisa)."
        } else {
            "Your fire is ash. Listen for 10 minutes to recover ($recoveryDaysRemaining days left)."
        }
        "RESET" -> if (isIndonesian) {
            "Streak telah direset. Dengarkan 10 menit untuk memulai lagi."
        } else {
            "Your streak has reset. Listen for 10 minutes to start again."
        }
        else -> when {
            goalReached && isIndonesian -> "Target harian tercapai"
            goalReached -> "Daily listening goal reached"
            isIndonesian -> "Dengarkan musik untuk menjaga api tetap menyala"
            else -> "Listen to music to keep your fire alive"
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
        modifier = modifier
            .fillMaxWidth()
            .clip(cardShape)
            .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.42f))
            .border(1.dp, ink.copy(alpha = 0.07f), cardShape)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            StreakFireGlyph(
                fireState = state.fireState,
                animationEnabled = fireAnimationEnabled && !reduceMotion,
                modifier = Modifier.size(34.dp),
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
        Text(
            text = statusMessage,
            style = MaterialTheme.typography.bodySmall,
            color = if (state.fireState == "ASH") Color(0xFF8D9299) else ink.copy(alpha = 0.68f),
        )
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                text = if (state.fireState == "ASH") {
                    if (isIndonesian) "Progres pemulihan" else "Recovery progress"
                } else {
                    if (isIndonesian) "Progres hari ini" else "Today's progress"
                },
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
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = if (isIndonesian) "Animasi api" else "Fire animation",
                    style = MaterialTheme.typography.labelLarge,
                    color = ink,
                )
                Text(
                    text = if (isIndonesian) "Visual saja, progres tetap berjalan" else "Visual only; tracking stays on",
                    style = MaterialTheme.typography.bodySmall,
                    color = ink.copy(alpha = 0.56f),
                )
            }
            Switch(
                checked = fireAnimationEnabled,
                onCheckedChange = onFireAnimationChanged,
            )
        }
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
                                    color = if (isActive) MaterialTheme.colorScheme.onPrimary else ink.copy(alpha = 0.7f),
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
