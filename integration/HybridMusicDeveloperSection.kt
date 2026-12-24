/**
 * HYBRID-MUSIC maintainer and community information.
 *
 * Upstream attribution is retained in LICENSE, SOURCE.md, and THIRD-PARTY-NOTICES.md.
 * This compact About section presents this app's maintainer and official contacts.
 */
package com.metrolist.shared.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

@Composable
internal fun HybridMusicDeveloperSection(
    onOpenUrl: (String) -> Unit,
) {
    val links =
        listOf(
            "WhatsApp" to "https://wa.me/628132753301",
            "WhatsApp Channel" to "https://whatsapp.com/channel/0029VbDXay93mFY9Aupwqg0O",
            "WhatsApp Group" to "https://chat.whatsapp.com/LYQPjhyIRtM2hRM9gGmlWj?s=cl&p=a&iam=2",
            "Telegram" to "https://t.me/its_kaeldraven",
            "Instagram" to "https://www.instagram.com/archen_rcj0",
        )

    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(28.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceContainerHigh.copy(alpha = 0.94f),
        ),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
        border = BorderStroke(0.75.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
    ) {
        Column(
            modifier = Modifier.fillMaxWidth().padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(
                text = "📢 INFORMASI RESMI — HYBRID-MUSIC",
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                text = "Halo pengguna HYBRID-MUSIC!",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                text = "Aplikasi ini dikembangkan dan dikelola oleh Putra Mayfarlando Ardiyanto.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )

            links.forEach { (label, url) ->
                Text(
                    text = "$label: $url",
                    modifier = Modifier.fillMaxWidth().clickable { onOpenUrl(url) }.padding(vertical = 5.dp),
                    style = MaterialTheme.typography.bodyLarge,
                    color = MaterialTheme.colorScheme.primary,
                )
            }

            Text(
                text = "Terima kasih sudah menggunakan HYBRID-MUSIC! ❤️",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                text = "— Putra Mayfarlando Ardiyanto",
                style = MaterialTheme.typography.labelLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}
