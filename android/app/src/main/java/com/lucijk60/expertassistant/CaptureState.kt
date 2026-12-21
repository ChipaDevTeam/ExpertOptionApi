package com.lucijk60.expertassistant

import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

internal object NotificationPermissionPolicy {
    fun requiresRuntimePermission(apiLevel: Int): Boolean = apiLevel >= 33
}

object CaptureState {
    private val mainHandler = Handler(Looper.getMainLooper())

    var isCapturing by mutableStateOf(false)
        private set
    var status by mutableStateOf("Stopped")
        private set
    var signal by mutableStateOf("WAIT")
        private set

    fun update(capturing: Boolean, newStatus: String) {
        if (Looper.myLooper() == Looper.getMainLooper()) {
            apply(capturing, newStatus)
        } else {
            mainHandler.post { apply(capturing, newStatus) }
        }
    }

    private fun apply(capturing: Boolean, newStatus: String) {
        isCapturing = capturing
        status = newStatus
        // Visual chart extraction and validated signal generation are not implemented yet.
        signal = "WAIT"
    }
}

/** Identity-based guard so late callbacks from an old capture cannot stop a new one. */
internal class CaptureSessionRegistry<T : Any> {
    private var active: T? = null

    @Synchronized
    fun current(): T? = active

    @Synchronized
    fun register(session: T) {
        check(active == null) { "A capture session is already active" }
        active = session
    }

    @Synchronized
    fun isCurrent(session: T): Boolean = active === session

    @Synchronized
    fun finish(session: T): Boolean {
        if (active !== session) return false
        active = null
        return true
    }
}
