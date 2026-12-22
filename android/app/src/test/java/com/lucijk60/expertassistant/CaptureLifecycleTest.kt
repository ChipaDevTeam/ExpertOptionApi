package com.lucijk60.expertassistant

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CaptureLifecycleTest {
    @Test
    fun notificationPermissionIsRuntimeRequiredOnlyFromAndroid13() {
        assertFalse(NotificationPermissionPolicy.requiresRuntimePermission(32))
        assertTrue(NotificationPermissionPolicy.requiresRuntimePermission(33))
        assertTrue(NotificationPermissionPolicy.requiresRuntimePermission(35))
    }

    @Test
    fun lateCallbackFromOldSessionCannotFinishNewSession() {
        val registry = CaptureSessionRegistry<Any>()
        val oldSession = Any()
        val newSession = Any()

        registry.register(oldSession)
        assertTrue(registry.finish(oldSession))
        registry.register(newSession)

        assertFalse(registry.isCurrent(oldSession))
        assertFalse(registry.finish(oldSession))
        assertTrue(registry.isCurrent(newSession))
        assertTrue(registry.finish(newSession))
    }

    @Test
    fun duplicateTeardownIsIdempotent() {
        val registry = CaptureSessionRegistry<Any>()
        val session = Any()
        registry.register(session)

        assertTrue(registry.finish(session))
        assertFalse(registry.finish(session))
        assertTrue(registry.current() == null)
    }
}
