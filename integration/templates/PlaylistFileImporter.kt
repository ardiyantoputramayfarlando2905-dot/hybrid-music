package com.music.bitchord.data.spotify

/**
 * Parses portable playlist files without resolving tracks or changing queue state.
 *
 * CSV accepts common title/name and artist/performer header names. M3U accepts
 * both plain file entries and #EXTINF metadata. Order and repeated entries are
 * preserved; matching and playlist creation remain the existing import flow's job.
 */
object PlaylistFileImporter {
    private const val MAX_TRACKS = 10_000

    fun parse(fileName: String, contents: String): List<SpotifyImportTrack> {
        val extension = fileName.substringAfterLast('.', "").lowercase()
        val cleaned = contents.removePrefix("\uFEFF")
        val tracks = when (extension) {
            "m3u", "m3u8" -> parseM3u(cleaned)
            "csv" -> parseCsv(cleaned)
            else -> throw IllegalArgumentException("Unsupported playlist file. Choose a CSV, M3U or M3U8 file.")
        }
        require(tracks.isNotEmpty()) { "The playlist file contains no readable tracks." }
        require(tracks.size <= MAX_TRACKS) { "The playlist contains too many tracks (maximum \${MAX_TRACKS})." }
        return tracks
    }

    private fun parseM3u(contents: String): List<SpotifyImportTrack> {
        val result = mutableListOf<SpotifyImportTrack>()
        var pending: SpotifyImportTrack? = null
        contents.lineSequence().forEach { raw ->
            val line = raw.trim()
            if (line.isEmpty()) return@forEach
            if (line.startsWith("#EXTINF:", ignoreCase = true)) {
                val metadata = line.substringAfter(',', "").trim()
                pending = metadata.toTrack()
                return@forEach
            }
            if (line.startsWith("#")) return@forEach
            val track = pending ?: fileEntry(line)
            pending = null
            if (track.title.isNotBlank()) result += track
        }
        return result
    }

    private fun fileEntry(path: String): SpotifyImportTrack {
        val name = path.substringAfterLast('/').substringAfterLast('\\')
            .substringBeforeLast('.', path.substringAfterLast('/').substringAfterLast('\\'))
            .trim()
        return name.toTrack()
    }

    private fun String.toTrack(): SpotifyImportTrack {
        val value = trim()
        val split = value.indexOf(" - ")
        return if (split > 0 && split < value.lastIndex - 2) {
            SpotifyImportTrack(
                title = value.substring(split + 3).trim(),
                artist = value.substring(0, split).trim(),
            )
        } else {
            SpotifyImportTrack(title = value, artist = "")
        }
    }

    private fun parseCsv(contents: String): List<SpotifyImportTrack> {
        val rows = csvRows(contents)
            .map { row -> row.map(String::trim) }
            .filter { row -> row.any(String::isNotBlank) }
        if (rows.isEmpty()) return emptyList()

        val header = rows.first().map { it.trim().lowercase() }
        val titleColumn = header.indexOfFirst { it in TITLE_HEADERS }
        val artistColumn = header.indexOfFirst { it in ARTIST_HEADERS }
        val hasHeader = titleColumn >= 0 || artistColumn >= 0
        val titleIndex = if (hasHeader) titleColumn.takeIf { it >= 0 } ?: 0 else 0
        val artistIndex = if (hasHeader) artistColumn else if (rows.first().size > 1) 1 else -1

        return rows.drop(if (hasHeader) 1 else 0).mapNotNull { row ->
            val title = row.getOrNull(titleIndex).orEmpty().trim()
            val artist = row.getOrNull(artistIndex).orEmpty().trim()
            when {
                title.isBlank() -> null
                title.equals("title", ignoreCase = true) -> null
                else -> SpotifyImportTrack(title = title, artist = artist)
            }
        }
    }

    private fun detectDelimiter(contents: String): Char {
        val first = contents.lineSequence().firstOrNull { it.isNotBlank() }.orEmpty()
        return listOf(',', ';', '\t').maxByOrNull { delimiter ->
            first.count { it == delimiter }
        }?.takeIf { delimiter -> first.count { it == delimiter } > 0 } ?: ','
    }

    private fun csvRows(contents: String): List<List<String>> {
        val delimiter = detectDelimiter(contents)
        val rows = mutableListOf<List<String>>()
        var row = mutableListOf<String>()
        val field = StringBuilder()
        var quoted = false
        var index = 0

        while (index < contents.length) {
            val char = contents[index]
            when {
                char == '"' && quoted && contents.getOrNull(index + 1) == '"' -> {
                    field.append('"')
                    index++
                }
                char == '"' -> quoted = !quoted
                char == delimiter && !quoted -> {
                    row += field.toString()
                    field.setLength(0)
                }
                (char == '\n' || char == '\r') && !quoted -> {
                    row += field.toString()
                    field.setLength(0)
                    if (row.any(String::isNotBlank)) rows += row
                    row = mutableListOf()
                    if (char == '\r' && contents.getOrNull(index + 1) == '\n') index++
                }
                else -> field.append(char)
            }
            index++
        }
        row += field.toString()
        if (row.any(String::isNotBlank)) rows += row
        require(!quoted) { "The CSV file contains an unfinished quoted field." }
        return rows
    }

    private val TITLE_HEADERS = setOf("title", "track", "track name", "song", "song name", "name")
    private val ARTIST_HEADERS = setOf("artist", "artists", "performer", "album artist")
}
