package com.music.bitchord.data.spotify

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class PlaylistFileImporterTest {
    @Test
    fun parsesCsvHeadersAndQuotedCommas() {
        val tracks = PlaylistFileImporter.parse(
            "mix.csv",
            "Title,Artist\n\"Hello, Goodbye\",The Beatles\nDreams,Fleetwood Mac\n",
        )
        assertEquals(
            listOf(
                SpotifyImportTrack("Hello, Goodbye", "The Beatles"),
                SpotifyImportTrack("Dreams", "Fleetwood Mac"),
            ),
            tracks,
        )
    }

    @Test
    fun parsesSemicolonSeparatedCsvWithoutHeaders() {
        val tracks = PlaylistFileImporter.parse("mix.csv", "Song One;Artist One\nSong Two;Artist Two")
        assertEquals(
            listOf(SpotifyImportTrack("Song One", "Artist One"), SpotifyImportTrack("Song Two", "Artist Two")),
            tracks,
        )
    }

    @Test
    fun parsesM3uExtInfAndPlainEntriesInOrder() {
        val tracks = PlaylistFileImporter.parse(
            "mix.m3u",
            "#EXTM3U\n#EXTINF:210,Artist A - First Song\nfirst.mp3\nsecond.flac\n",
        )
        assertEquals(
            listOf(
                SpotifyImportTrack("First Song", "Artist A"),
                SpotifyImportTrack("second", ""),
            ),
            tracks,
        )
    }

    @Test
    fun rejectsUnsupportedOrEmptyFiles() {
        assertThrows(IllegalArgumentException::class.java) {
            PlaylistFileImporter.parse("mix.txt", "track")
        }
        assertThrows(IllegalArgumentException::class.java) {
            PlaylistFileImporter.parse("mix.m3u", "#EXTM3U\n# comment")
        }
    }
}
