package com.music.bitchord.ui.screens

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import kotlin.math.PI
import kotlin.math.sin

/**
 * Shared fire visual for Home and Replay. The active flame changes its silhouette,
 * lean and inner tongues; disabling animation removes the repeating transition.
 */
@Composable
fun StreakFireGlyph(
    fireState: String,
    animationEnabled: Boolean,
    modifier: Modifier = Modifier,
) {
    if (fireState == "ACTIVE" && animationEnabled) {
        val transition = rememberInfiniteTransition(label = "streakFire")
        val phase by transition.animateFloat(
            initialValue = 0f,
            targetValue = (2.0 * PI).toFloat(),
            animationSpec = infiniteRepeatable(
                animation = tween(1_050, easing = LinearEasing),
                repeatMode = RepeatMode.Restart,
            ),
            label = "streakFirePhase",
        )
        FlameCanvas(fireState = fireState, phase = phase, modifier = modifier)
    } else {
        FlameCanvas(fireState = fireState, phase = 0.42f, modifier = modifier)
    }
}

@Composable
private fun FlameCanvas(
    fireState: String,
    phase: Float,
    modifier: Modifier,
) {
    Canvas(modifier = modifier) {
        val w = size.width
        val h = size.height
        val isActive = fireState == "ACTIVE"
        val isAsh = fireState == "ASH"

        if (isAsh) {
            // A settled ash bed and a few quiet smoke wisps; never animated.
            drawCircle(
                color = Color(0xFF858B93).copy(alpha = 0.22f),
                radius = w * 0.18f,
                center = Offset(w * 0.34f, h * 0.78f),
            )
            drawCircle(
                color = Color(0xFF858B93).copy(alpha = 0.34f),
                radius = w * 0.14f,
                center = Offset(w * 0.58f, h * 0.82f),
            )
            drawCircle(
                color = Color(0xFF777D85).copy(alpha = 0.24f),
                radius = w * 0.055f,
                center = Offset(w * 0.43f, h * 0.28f),
            )
            drawCircle(
                color = Color(0xFF777D85).copy(alpha = 0.18f),
                radius = w * 0.035f,
                center = Offset(w * 0.60f, h * 0.18f),
            )
            drawCircle(
                color = Color(0xFFC17A45).copy(alpha = 0.65f),
                radius = w * 0.045f,
                center = Offset(w * 0.52f, h * 0.79f),
            )
            return@Canvas
        }

        val flicker = if (isActive) sin(phase.toDouble()).toFloat() else 0f
        val lean = if (isActive) sin((phase * 0.73f + 0.8f).toDouble()).toFloat() else 0f
        val tipX = w * (0.50f + 0.045f * flicker)
        val sideX = w * (0.37f + 0.025f * lean)
        val muted = Color(0xFF858B93)

        val outer = Path().apply {
            moveTo(w * 0.50f, h * 0.97f)
            cubicTo(w * 0.10f, h * 0.84f, w * (0.13f - 0.02f * lean), h * 0.49f, sideX, h * 0.18f)
            cubicTo(w * (0.30f + 0.02f * lean), h * 0.43f, w * (0.56f + 0.02f * flicker), h * 0.37f, tipX, h * 0.035f)
            cubicTo(w * 0.76f, h * 0.34f, w * (0.99f + 0.01f * lean), h * 0.57f, w * 0.50f, h * 0.97f)
            close()
        }
        if (isActive) {
            drawPath(
                path = outer,
                brush = Brush.verticalGradient(
                    colors = listOf(Color(0xFFFFE082), Color(0xFFFF8F00), Color(0xFFE64A19)),
                    startY = 0f,
                    endY = h,
                ),
            )

            val leftTongue = Path().apply {
                moveTo(w * 0.31f, h * 0.82f)
                cubicTo(w * 0.20f, h * 0.66f, w * (0.28f + 0.02f * flicker), h * 0.50f, w * (0.43f + 0.02f * lean), h * 0.39f)
                cubicTo(w * 0.40f, h * 0.60f, w * 0.48f, h * 0.66f, w * 0.46f, h * 0.85f)
                close()
            }
            drawPath(leftTongue, Color(0xFFFFB74D))

            val inner = Path().apply {
                moveTo(w * 0.51f, h * 0.88f)
                cubicTo(w * 0.34f, h * 0.75f, w * (0.47f + 0.02f * lean), h * 0.57f, tipX, h * 0.30f)
                cubicTo(w * 0.69f, h * 0.53f, w * 0.70f, h * 0.75f, w * 0.51f, h * 0.88f)
                close()
            }
            drawPath(
                path = inner,
                brush = Brush.verticalGradient(
                    colors = listOf(Color(0xFFFFF8D6), Color(0xFFFFC34D), Color(0xFFFF8A30)),
                    startY = h * 0.25f,
                    endY = h * 0.90f,
                ),
            )

            // Small embers drift independently of the main flame contour.
            val emberX = w * (0.28f + 0.06f * flicker)
            val emberY = h * (0.31f + 0.025f * lean)
            drawCircle(Color(0xFFFFD56A).copy(alpha = 0.68f), w * 0.035f, Offset(emberX, emberY))
            drawCircle(Color(0xFFFFA23A).copy(alpha = 0.52f), w * 0.025f, Offset(w * 0.73f, h * (0.22f - 0.02f * flicker)))
        } else {
            drawPath(outer, muted.copy(alpha = 0.52f))
        }
    }
}
