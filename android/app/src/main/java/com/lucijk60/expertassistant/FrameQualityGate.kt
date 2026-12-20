package com.lucijk60.expertassistant

data class FrameAssessment(val usable: Boolean, val reason: String)

object FrameQualityGate {
    fun assess(width: Int, height: Int, bufferBytes: Int): FrameAssessment {
        if (width < 320 || height < 200) {
            return FrameAssessment(false, "Captured frame is too small for review")
        }
        if (bufferBytes <= 0) {
            return FrameAssessment(false, "Captured frame contains no readable pixels")
        }
        return FrameAssessment(true, "Frame dimensions are readable; chart recognition is not available")
    }
}
