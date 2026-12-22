package com.lucijk60.expertassistant

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FrameQualityGateTest {
    @Test
    fun rejectsSmallFrames() {
        assertFalse(FrameQualityGate.assess(200, 100, 80000).usable)
    }

    @Test
    fun rejectsEmptyBuffers() {
        assertFalse(FrameQualityGate.assess(1080, 1920, 0).usable)
    }

    @Test
    fun acceptsOnlyDimensionallyReadableFrame() {
        val result = FrameQualityGate.assess(1080, 1920, 1080 * 1920 * 4)
        assertTrue(result.usable)
        assertTrue(result.reason.contains("recognition is not available"))
    }
}
