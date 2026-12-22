package com.lucijk60.expertassistant

import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class OverlayService : Service() {
    private var windowManager: WindowManager? = null
    private var overlayView: LinearLayout? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopOverlay()
            stopSelf()
            return START_NOT_STICKY
        }
        if (!Settings.canDrawOverlays(this)) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (overlayView == null) showOverlay()
        return START_NOT_STICKY
    }

    private fun showOverlay() {
        windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(22, 16, 22, 12)
            setBackgroundColor(Color.argb(235, 18, 32, 45))
        }
        val title = TextView(this).apply {
            text = "EO2 · WAIT"
            setTextColor(Color.rgb(255, 200, 87))
            textSize = 18f
            typeface = Typeface.DEFAULT_BOLD
        }
        val status = TextView(this).apply {
            text = "Chart recognition unavailable"
            setTextColor(Color.WHITE)
            textSize = 12f
        }
        val stop = Button(this).apply {
            text = "Hide"
            setOnClickListener {
                stopOverlay()
                stopSelf()
            }
        }
        panel.addView(title)
        panel.addView(status)
        panel.addView(stop)
        val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }
        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            type,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.END
            x = 20
            y = 140
        }
        try {
            windowManager?.addView(panel, params)
            overlayView = panel
        } catch (_: SecurityException) {
            stopSelf()
        }
    }

    private fun stopOverlay() {
        try {
            overlayView?.let { windowManager?.removeView(it) }
        } catch (_: IllegalArgumentException) {
            // The system may have already removed the overlay after permission changes.
        } finally {
            overlayView = null
            windowManager = null
        }
    }

    override fun onDestroy() {
        stopOverlay()
        super.onDestroy()
    }

    companion object {
        const val ACTION_STOP = "com.lucijk60.expertassistant.STOP_OVERLAY"
    }
}
