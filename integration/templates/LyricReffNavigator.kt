package com.music.bitchord.data.lyrics

object LyricReffNavigator {
    private val marker = Regex("\\b(reff|refrain|chorus)\\b", RegexOption.IGNORE_CASE)

    fun nextTimeMs(lines: List<LyricLine>, positionMs: Long): Long? {
        val timed = lines.filter { it.timeMs > 0L && it.text.isNotBlank() }
        val marked = timed.firstOrNull {
            it.timeMs > positionMs && marker.containsMatchIn(it.text)
        }
        if (marked != null) return marked.timeMs

        val repeatedPairs = timed
            .zipWithNext()
            .filter { (first, second) -> second.timeMs > first.timeMs }
            .groupBy { (first, second) -> "${normalize(first.text)}\u0000${normalize(second.text)}" }
            .values
            .filter { it.size > 1 }
            .flatten()
            .map { it.first.timeMs }
            .filter { it > positionMs }
        if (repeatedPairs.isNotEmpty()) return repeatedPairs.minOrNull()

        val repeatedLines = timed
            .groupBy { normalize(it.text) }
            .values
            .filter { it.size > 1 }
            .flatten()
            .map { it.timeMs }
            .filter { it > positionMs }
        return repeatedLines.minOrNull()
    }

    private fun normalize(text: String): String =
        text.lowercase().filter { it.isLetterOrDigit() }
}
