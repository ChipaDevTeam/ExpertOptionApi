package com.lucijk60.expertassistant

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

object CaptureState {
    var isCapturing by mutableStateOf(false)
        private set
    var status by mutableStateOf("Stopped")
        private set
    var signal by mutableStateOf("WAIT")
        private set

    fun update(capturing: Boolean, newStatus: String) {
        isCapturing = capturing
        status = newStatus
        // Visual chart extraction and validated signal generation are not implemented yet.
        signal = "WAIT"
    }
}
