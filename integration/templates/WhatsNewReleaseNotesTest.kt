package com.music.bitchord.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class WhatsNewReleaseNotesTest {
    @Test
    fun releaseMetadataPreservesPublishedVersionDateAndBody() {
        val release = Json.parseToJsonElement(
            """
            {
              "tag_name": "v7.1.3",
              "name": "HYBRID-MUSIC 7.1.3",
              "published_at": "2026-12-29T20:00:00Z",
              "body": "## New Features\n- Release notes",
              "html_url": "https://github.com/example/releases/tag/v7.1.3"
            }
            """.trimIndent(),
        ) as JsonObject

        val notes = AppUpdateChecker.releaseNotesFrom(release)

        assertEquals("7.1.3", notes?.version)
        assertEquals("2026-12-29T20:00:00Z", notes?.publishedAt)
        assertEquals("## New Features\n- Release notes", notes?.body)
        assertEquals("https://github.com/example/releases/tag/v7.1.3", notes?.releaseUrl)
    }

    @Test
    fun draftAndInvalidTagsAreNotShownAsReleaseNotes() {
        val draft = Json.parseToJsonElement(
            """{"draft":true,"tag_name":"v7.1.3"}""",
        ) as JsonObject
        val invalid = Json.parseToJsonElement(
            """{"draft":false,"tag_name":"preview"}""",
        ) as JsonObject
        val malformed = Json.parseToJsonElement(
            """{"draft":false,"tag_name":{"unexpected":"value"}}""",
        ) as JsonObject

        assertNull(AppUpdateChecker.releaseNotesFrom(draft))
        assertNull(AppUpdateChecker.releaseNotesFrom(invalid))
        assertNull(AppUpdateChecker.releaseNotesFrom(malformed))
    }
}
