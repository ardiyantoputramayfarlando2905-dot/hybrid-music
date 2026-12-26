package com.music.bitchord.data.lyrics

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import java.security.MessageDigest

object CustomSyncedLyrics {
    private const val PREFERENCES = "hybrid_custom_synced_lyrics"
    private const val MAX_LRC_CHARS = 1_000_000
    val revision = MutableStateFlow(0L)

    fun forVideoId(context: Context, videoId: String): List<LyricLine>? {
        if (videoId.isBlank()) return null
        val raw = context.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE)
            .getString(key(videoId), null)
            ?: return null
        return LrcLib.parseLrc(raw).takeIf { lines ->
            lines.any { it.timeMs > 0L && it.text.isNotBlank() }
        }
    }

    fun save(context: Context, videoId: String, rawLrc: String): Result<Unit> {
        if (videoId.isBlank()) return Result.failure(IllegalArgumentException("No track is playing"))
        if (rawLrc.length > MAX_LRC_CHARS) {
            return Result.failure(IllegalArgumentException("Lyrics exceed the 1 MB limit"))
        }
        val lines = LrcLib.parseLrc(rawLrc)
        if (lines.none { it.timeMs > 0L && it.text.isNotBlank() }) {
            return Result.failure(IllegalArgumentException("Add at least one timestamped lyric line"))
        }
        context.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE)
            .edit()
            .putString(key(videoId), rawLrc)
            .apply()
        revision.value += 1
        return Result.success(Unit)
    }

    private fun key(videoId: String): String {
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(videoId.toByteArray(Charsets.UTF_8))
        return digest.joinToString("") { byte -> "%02x".format(byte) }
    }
}
