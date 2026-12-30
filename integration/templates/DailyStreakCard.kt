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
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.LocalFireDepartment
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.music.bitchord.data.stats.ListeningStreak
import java.time.format.TextStyle
import java.util.Locale

@Composable
internal fun DailyStreakCard(streak: ListeningStreak, dark: Boolean) {
    val foreground = if (dark) Color.White else Color.Black
    val active = MaterialTheme.colorScheme.primary
    val isIndonesian = Locale.getDefault().language == "id"
    val streakLabel = if (isIndonesian) "hari beruntun" else "day streak"
    val bestLabel = if (isIndonesian) "Terbaik" else "Best"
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
                modifier = Modifier.size(22.dp),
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
            streak.recentDays.forEach { day ->
                Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(5.dp)) {
                    Text(
                        text = day.dayOfWeek.getDisplayName(TextStyle.NARROW, Locale.getDefault()),
                        style = MaterialTheme.typography.labelSmall,
                        color = foreground.copy(alpha = 0.55f),
                    )
                    Box(
                        modifier = Modifier
                            .size(24.dp)
                            .background(
                                if (day in streak.recentActiveDays) active else foreground.copy(alpha = 0.10f),
                                CircleShape,
                            ),
                    )
                }
            }
        }
    }
}
