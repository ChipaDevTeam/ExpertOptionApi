package com.lucijk60.expertassistant

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat

class MainActivity : ComponentActivity() {
    private var captureRequestPending = false

    private val notificationPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) {
            launchCaptureConsent()
        } else {
            captureRequestPending = false
            CaptureState.update(false, "Notification permission is required for visible screen capture; enable it and retry")
        }
    }

    private val captureConsent = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        captureRequestPending = false
        val data = result.data
        if (result.resultCode == Activity.RESULT_OK && data != null) {
            try {
                val serviceIntent = Intent(this, ProjectionService::class.java)
                    .putExtra(ProjectionService.EXTRA_RESULT_CODE, result.resultCode)
                    .putExtra(ProjectionService.EXTRA_RESULT_DATA, data)
                ContextCompat.startForegroundService(this, serviceIntent)
            } catch (_: SecurityException) {
                CaptureState.update(false, "Android rejected screen capture setup; check notification and capture permissions")
            }
        } else {
            CaptureState.update(false, "Capture permission was not granted")
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                Surface(modifier = Modifier.fillMaxSize(), color = Color(0xFF101820)) {
                    AssistantDashboard(
                        onStartCapture = ::requestCapture,
                        onStop = ::stopAll,
                        onEnableOverlay = ::enableOverlay,
                        onStartOverlay = ::startOverlay,
                    )
                }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        if (CaptureState.isCapturing && !hasNotificationPermission()) {
            stopAll()
            CaptureState.update(false, "Notification permission was revoked; capture stopped")
        }
    }

    private fun hasNotificationPermission(): Boolean =
        !NotificationPermissionPolicy.requiresRuntimePermission(Build.VERSION.SDK_INT) ||
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED

    private fun requestCapture() {
        if (CaptureState.isCapturing || captureRequestPending) return
        captureRequestPending = true
        if (NotificationPermissionPolicy.requiresRuntimePermission(Build.VERSION.SDK_INT) && !hasNotificationPermission()) {
            notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else {
            launchCaptureConsent()
        }
    }

    private fun launchCaptureConsent() {
        val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        captureConsent.launch(manager.createScreenCaptureIntent())
    }

    private fun stopAll() {
        captureRequestPending = false
        stopService(Intent(this, ProjectionService::class.java))
        stopService(Intent(this, OverlayService::class.java).setAction(OverlayService.ACTION_STOP))
        CaptureState.update(false, "Stopped by user")
    }

    private fun enableOverlay() {
        if (!Settings.canDrawOverlays(this)) {
            val intent = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
            startActivity(intent)
        }
    }

    private fun startOverlay() {
        if (Settings.canDrawOverlays(this)) {
            startService(Intent(this, OverlayService::class.java))
        } else {
            enableOverlay()
        }
    }
}

@Composable
private fun AssistantDashboard(
    onStartCapture: () -> Unit,
    onStop: () -> Unit,
    onEnableOverlay: () -> Unit,
    onStartOverlay: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF101820))
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("EO2 Signal Assistant", color = Color.White, style = MaterialTheme.typography.headlineSmall)
        Text("SIGNAL-ONLY · no orders are placed", color = Color(0xFF9FB3C8))
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Current signal", style = MaterialTheme.typography.titleMedium)
                Text(CaptureState.signal, color = Color(0xFFFFC857), style = MaterialTheme.typography.headlineMedium)
                Text("Confidence: not calibrated", color = Color.Gray)
                Text(CaptureState.status, color = Color.DarkGray)
            }
        }
        Text("Screen capture is requested through Android's system consent dialog. Frames are not saved or uploaded by this app.", color = Color(0xFFCBD5E1))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Button(onClick = onStartCapture, enabled = !CaptureState.isCapturing) { Text("Start analysis") }
            Button(onClick = onStop, enabled = CaptureState.isCapturing) { Text("Stop") }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Button(onClick = onEnableOverlay) { Text("Overlay permission") }
            Button(onClick = onStartOverlay) { Text("Show WAIT overlay") }
        }
        Spacer(modifier = Modifier.height(4.dp))
        Text("Screen capture is experimental. Chart recognition is not implemented; the app remains at WAIT.", color = Color(0xFFFFC857))
        Text("Every trading decision and action remains with you in the broker app.", color = Color(0xFFCBD5E1))
    }
}
