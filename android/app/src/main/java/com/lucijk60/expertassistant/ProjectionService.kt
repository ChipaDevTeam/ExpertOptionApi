package com.lucijk60.expertassistant

import android.app.Activity
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.os.Looper
import android.os.SystemClock
import android.util.DisplayMetrics
import android.view.WindowManager
import androidx.core.app.NotificationCompat
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.RejectedExecutionException
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong

class ProjectionService : Service() {
    private var projection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var imageReader: ImageReader? = null
    private var captureThread: HandlerThread? = null
    private var captureHandler: Handler? = null
    @Volatile private var stopping = false
    private val mainHandler = Handler(Looper.getMainLooper())
    @Volatile private var bridgeSession: BridgeSession? = null

    private class BridgeSession(val executor: ExecutorService) {
        val requestInFlight = AtomicBoolean(false)
        val lastRequestAt = AtomicLong(Long.MIN_VALUE)
    }

    private val projectionCallback = object : MediaProjection.Callback() {
        override fun onStop() {
            releaseCapture(stopProjection = false)
            CaptureState.update(false, "Android capture permission ended")
            stopSelf()
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            releaseCapture(stopProjection = true)
            CaptureState.update(false, "Stopped by user")
            stopSelf()
            return START_NOT_STICKY
        }
        if (projection != null) return START_NOT_STICKY
        val resultCode = intent?.getIntExtra(EXTRA_RESULT_CODE, Activity.RESULT_CANCELED) ?: Activity.RESULT_CANCELED
        val data = if (Build.VERSION.SDK_INT >= 33) {
            intent?.getParcelableExtra(EXTRA_RESULT_DATA, Intent::class.java)
        } else {
            @Suppress("DEPRECATION")
            intent?.getParcelableExtra(EXTRA_RESULT_DATA)
        }
        if (resultCode != Activity.RESULT_OK || data == null) {
            CaptureState.update(false, "Capture permission data is missing")
            stopSelf()
            return START_NOT_STICKY
        }

        stopping = false
        startCaptureForeground()
        val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        projection = manager.getMediaProjection(resultCode, data)
        if (projection == null) {
            CaptureState.update(false, "Android did not create a capture session")
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
            return START_NOT_STICKY
        }
        bridgeSession?.executor?.shutdownNow()
        bridgeSession = BridgeSession(Executors.newSingleThreadExecutor())
        captureThread = HandlerThread("eo2-frame-capture").also { it.start() }
        captureHandler = Handler(captureThread!!.looper)
        projection!!.registerCallback(projectionCallback, captureHandler)
        if (!startVirtualDisplay(projection!!)) {
            releaseCapture(stopProjection = true)
            CaptureState.update(false, "Android could not create the screen capture display")
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
            return START_NOT_STICKY
        }
        CaptureState.update(true, "Capture active; chart recognition is not available, so signal remains WAIT")
        return START_NOT_STICKY
    }

    private fun startCaptureForeground() {
        val channelId = "eo2_capture"
        val notificationManager = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            notificationManager.createNotificationChannel(
                NotificationChannel(channelId, "Screen analysis", NotificationManager.IMPORTANCE_LOW)
            )
        }
        val stopIntent = PendingIntent.getService(
            this,
            1,
            Intent(this, ProjectionService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val notification = NotificationCompat.Builder(this, channelId)
            .setSmallIcon(android.R.drawable.ic_menu_view)
            .setContentTitle("EO2 screen analysis is active")
            .setContentText("No screenshots are saved or uploaded. Tap Stop to end capture.")
            .setOngoing(true)
            .addAction(0, "Stop", stopIntent)
            .build()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    private fun startVirtualDisplay(mediaProjection: MediaProjection): Boolean {
        val metrics = DisplayMetrics()
        @Suppress("DEPRECATION")
        (getSystemService(Context.WINDOW_SERVICE) as WindowManager).defaultDisplay.getRealMetrics(metrics)
        val width = metrics.widthPixels.coerceAtLeast(1)
        val height = metrics.heightPixels.coerceAtLeast(1)
        val reader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 2)
        imageReader = reader
        reader.setOnImageAvailableListener({ source ->
            val image = source.acquireLatestImage() ?: return@setOnImageAvailableListener
            try {
                val bytes = image.planes.firstOrNull()?.buffer?.remaining() ?: 0
                val assessment = FrameQualityGate.assess(image.width, image.height, bytes)
                if (assessment.usable) {
                    // The bridge receives only these dimensions and a timestamp,
                    // never the Image, buffer, or screenshot pixels.
                    requestPythonBridge(image.width, image.height)
                } else {
                    mainHandler.post {
                        if (CaptureState.isCapturing) {
                            CaptureState.update(true, "Capture active; ${assessment.reason}. Signal remains WAIT.")
                        }
                    }
                }
            } finally {
                image.close()
            }
        }, captureHandler)
        virtualDisplay = mediaProjection.createVirtualDisplay(
            "EO2 signal-only observation",
            width,
            height,
            metrics.densityDpi,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            reader.surface,
            null,
            captureHandler,
        )
        return virtualDisplay != null
    }

    private fun requestPythonBridge(frameWidth: Int, frameHeight: Int) {
        val session = bridgeSession ?: return
        val now = SystemClock.elapsedRealtime()
        val lastRequestAt = session.lastRequestAt.get()
        if (lastRequestAt != Long.MIN_VALUE && now - lastRequestAt < BRIDGE_POLL_INTERVAL_MS) return
        if (!session.requestInFlight.compareAndSet(false, true)) return
        session.lastRequestAt.set(now)
        try {
            session.executor.execute {
                val status = PythonBridgeClient().analyze(frameWidth, frameHeight)
                session.requestInFlight.set(false)
                mainHandler.post {
                    if (bridgeSession === session && CaptureState.isCapturing && !stopping) {
                        CaptureState.update(true, status)
                    }
                }
            }
        } catch (_: RejectedExecutionException) {
            session.requestInFlight.set(false)
        }
    }

    @Synchronized
    private fun releaseCapture(stopProjection: Boolean) {
        if (stopping) return
        stopping = true
        try {
            imageReader?.setOnImageAvailableListener(null, null)
            virtualDisplay?.release()
            imageReader?.close()
            projection?.unregisterCallback(projectionCallback)
            if (stopProjection) projection?.stop()
        } catch (_: RuntimeException) {
            // Resources may already have been released by Android after permission revocation.
        } finally {
            virtualDisplay = null
            imageReader = null
            projection = null
            captureThread?.quitSafely()
            captureThread = null
            captureHandler = null
            val oldBridgeSession = bridgeSession
            bridgeSession = null
            oldBridgeSession?.executor?.shutdownNow()
        }
    }

    override fun onDestroy() {
        releaseCapture(stopProjection = true)
        CaptureState.update(false, "Stopped")
        stopForeground(STOP_FOREGROUND_REMOVE)
        super.onDestroy()
    }

    companion object {
        const val ACTION_STOP = "com.lucijk60.expertassistant.STOP_CAPTURE"
        const val EXTRA_RESULT_CODE = "capture_result_code"
        const val EXTRA_RESULT_DATA = "capture_result_data"
        private const val NOTIFICATION_ID = 4201
        private const val BRIDGE_POLL_INTERVAL_MS = 60_000L
    }
}
