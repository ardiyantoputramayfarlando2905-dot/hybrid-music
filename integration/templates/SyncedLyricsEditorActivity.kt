package com.music.bitchord.ui.screens

import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.ArrowBack
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.music.bitchord.data.lyrics.CustomSyncedLyrics
import com.music.bitchord.data.lyrics.LrcLib
import com.music.bitchord.data.lyrics.LyricReffNavigator
import com.music.bitchord.data.lyrics.toLrc
import com.music.bitchord.playback.rememberMediaController
import com.music.bitchord.R
import com.music.bitchord.ui.theme.BitChordTheme
import kotlinx.coroutines.delay
import java.util.Locale

class SyncedLyricsEditorActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            val font by com.music.bitchord.data.settings.AppSettings.appFont.collectAsStateWithLifecycle()
            BitChordTheme(font = font) {
                SyncedLyricsEditor(onClose = ::finish)
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SyncedLyricsEditor(onClose: () -> Unit) {
    val context = LocalContext.current
    val controller = rememberMediaController()
    var positionMs by remember { mutableLongStateOf(0L) }
    var field by remember { mutableStateOf(TextFieldValue()) }
    val trackId = controller?.currentMediaItem?.mediaId.orEmpty()
    val trackTitle = controller?.currentMediaItem?.mediaMetadata?.title?.toString().orEmpty()
    val scroll = rememberScrollState()

    LaunchedEffect(trackId) {
        if (trackId.isNotBlank()) {
            CustomSyncedLyrics.forVideoId(context, trackId)?.let { field = TextFieldValue(it.toLrc()) }
        }
    }

    LaunchedEffect(controller) {
        while (true) {
            positionMs = controller?.currentPosition?.coerceAtLeast(0L) ?: 0L
            delay(200)
        }
    }

    val openLyrics = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        runCatching {
            context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
                ?: error(context.getString(R.string.synced_lyrics_editor_read_failed))
        }.onSuccess { field = TextFieldValue(it) }
            .onFailure {
                Toast.makeText(
                    context,
                    context.getString(R.string.synced_lyrics_editor_open_failed, it.message.orEmpty()),
                    Toast.LENGTH_LONG,
                ).show()
            }
    }
    val exportLyrics = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("application/x-lrc"),
    ) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        runCatching {
            context.contentResolver.openOutputStream(uri)?.bufferedWriter()?.use { it.write(field.text) }
                ?: error(context.getString(R.string.synced_lyrics_editor_write_failed))
        }.onSuccess {
            Toast.makeText(context, context.getString(R.string.synced_lyrics_editor_exported), Toast.LENGTH_SHORT).show()
        }.onFailure {
            Toast.makeText(
                context,
                context.getString(R.string.synced_lyrics_editor_export_failed, it.message.orEmpty()),
                Toast.LENGTH_LONG,
            ).show()
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(stringResource(R.string.synced_lyrics_editor)) },
                navigationIcon = {
                    IconButton(onClick = onClose) {
                        Icon(Icons.Rounded.ArrowBack, contentDescription = stringResource(R.string.back))
                    }
                },
            )
        },
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(scroll)
                .padding(horizontal = 20.dp, vertical = 12.dp),
        ) {
            Text(
                text = if (trackId.isBlank()) {
                    stringResource(R.string.synced_lyrics_editor_start_playback)
                } else {
                    stringResource(
                        R.string.synced_lyrics_editor_current_track,
                        trackTitle.ifBlank { trackId },
                    )
                },
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(Modifier.height(12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = { openLyrics.launch(arrayOf("text/*", "application/octet-stream")) }) {
                    Text(stringResource(R.string.synced_lyrics_editor_import))
                }
                TextButton(onClick = { exportLyrics.launch("lyrics.lrc") }) {
                    Text(stringResource(R.string.synced_lyrics_editor_export))
                }
                TextButton(
                    onClick = {
                        val stamp = formatTimestamp(positionMs)
                        val start = field.selection.start.coerceIn(0, field.text.length)
                        val end = field.selection.end.coerceIn(start, field.text.length)
                        val prefix = field.text.substring(0, start)
                        val separator = if (prefix.isNotEmpty() && !prefix.endsWith('\n')) "\n" else ""
                        val insertion = "$separator$stamp"
                        val text = prefix + insertion + field.text.substring(end)
                        val cursor = prefix.length + insertion.length
                        field = TextFieldValue(text, TextRange(cursor))
                    },
                    enabled = trackId.isNotBlank(),
                ) {
                    Icon(Icons.Rounded.PlayArrow, contentDescription = null)
                    Text("Timestamp")
                }
                TextButton(
                    onClick = {
                        LyricReffNavigator.nextTimeMs(LrcLib.parseLrc(field.text), positionMs)
                            ?.let { controller?.seekTo(it) }
                            ?: Toast.makeText(
                                context,
                                context.getString(R.string.synced_lyrics_editor_no_reff),
                                Toast.LENGTH_SHORT,
                            ).show()
                    },
                    enabled = trackId.isNotBlank(),
                ) {
                    Text(stringResource(R.string.ke_reff))
                }
            }
            OutlinedTextField(
                value = field,
                onValueChange = { field = it },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(420.dp),
                label = { Text(stringResource(R.string.synced_lyrics_editor_lrc)) },
                supportingText = { Text(stringResource(R.string.synced_lyrics_editor_timestamp_help)) },
                minLines = 12,
            )
            Spacer(Modifier.height(12.dp))
            Button(
                onClick = {
                    CustomSyncedLyrics.save(context, trackId, field.text)
                        .onSuccess {
                            Toast.makeText(
                                context,
                                context.getString(R.string.synced_lyrics_editor_saved),
                                Toast.LENGTH_SHORT,
                            ).show()
                        }
                        .onFailure {
                            Toast.makeText(context, it.message ?: "Could not save lyrics", Toast.LENGTH_LONG).show()
                        }
                },
                enabled = trackId.isNotBlank(),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text(stringResource(R.string.synced_lyrics_editor_save))
            }
        }
    }
}

private fun formatTimestamp(positionMs: Long): String {
    val minutes = positionMs / 60_000
    val seconds = positionMs / 1_000 % 60
    val centiseconds = positionMs % 1_000 / 10
    return String.format(Locale.ROOT, "[%02d:%02d.%02d]", minutes, seconds, centiseconds)
}
