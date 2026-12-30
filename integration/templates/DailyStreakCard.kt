package com.music.bitchord.ui.replay

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.snap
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
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.LocalFireDepartment
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.music.bitchord.data.settings.AppSettings
import com.music.bitchord.data.stats.ListeningStreak
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.TextStyle
import java.util.Locale

@Composable
internal fun DailyStreakCard(streak: ListeningStreak, dark: Boolean) {
    val foreground = if (dark) Color.White else Color.Black
    val active = MaterialTheme.colorScheme.primary
    val isIndonesian = Locale.getDefault().language == "id"
    val streakLabel = if (isIndonesian) "hari beruntun" else "day streak"
    val bestLabel = if (isIndonesian) "Terbaik" else "Best"
    val today = LocalDate.now(ZoneId.systemDefault())
    val goalReachedToday = today in streak.recentActiveDays
    val reduceMotion by AppSettings.reduceAnimation.collectAsStateWithLifecycle()
    val flameScale by animateFloatAsState(
        targetValue = if (goalReachedToday) 1.12f else 1f,
        animationSpec = if (reduceMotion) snap() else spring(
            dampingRatio = 0.52f,
            stiffness = 420f,
        ),
        label = "dailyStreakFlame",
    )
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
            Icon(
                imageVector = Icons.Rounded.LocalFireDepartment,
                contentDescription = null,
                tint = active,
                modifier = Modifier
                    .size(24.dp)
                    .graphicsLayer {
                        scaleX = flameScale
                        scaleY = flameScale
                    },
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
                    textAlign = androidx.compose.ui.text.style.TextAlign.Center,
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
                                    color = if (isActive) {
                                        MaterialTheme.colorScheme.onPrimary
                                    } else {
                                        foreground.copy(alpha = 0.72f)
                                    },
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
