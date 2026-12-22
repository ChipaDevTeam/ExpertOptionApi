package com.lucijk60.expertassistant

import android.app.Activity
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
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
import androidx.core.content.ContextCompat
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.RejectedExecutionException
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong

class ProjectionService : Service() {
    private val mainHandler = Handler(Looper.getMainLooper())
    private val sessions = CaptureSessionRegistry<CaptureSession>()

    private class BridgeSession(val executor: ExecutorService) {
        val requestInFlight = AtomicBoolean(false)
        val lastRequestAt = AtomicLong(Long.MIN_VALUE)
    }

    private class CaptureSession(
        val projection: MediaProjection,
        val captureThread: HandlerThread,
        val captureHandler: Handler,
        val bridge: BridgeSession,
        val startId: Int,
        var width: Int,
        var height: Int,
        val densityDpi: Int,
    ) {
        val stopping = AtomicBoolean(false)
        var virtualDisplay: VirtualDisplay? = null
        var imageReader: ImageReader? = null
        var callback: MediaProjection.Callback? = null
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            val active = sessions.current()
            if (active != null) {
                stopSession(active, stopProjection = true, status = "Stopped by user")
            } else {
                CaptureState.update(false, "Stopped by user")
                stopForeground(STOP_FOREGROUND_REMOVE)
            }
            stopSelfResult(startId)
            return START_NOT_STICKY
        }
        if (sessions.current() != null) return START_NOT_STICKY
        if (!hasNotificationPermission()) {
            CaptureState.update(false, "Notification permission is required for visible screen capture")
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelfResult(startId)
            return START_NOT_STICKY
        }

        try {
            startCaptureForeground()
        } catch (_: RuntimeException) {
            CaptureState.update(false, "Could not start the required foreground notification")
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelfResult(startId)
            return START_NOT_STICKY
        }

        val resultCode = intent?.getIntExtra(EXTRA_RESULT_CODE, Activity.RESULT_CANCELED) ?: Activity.RESULT_CANCELED
        val data = if (Build.VERSION.SDK_INT >= 33) {
            intent?.getParcelableExtra(EXTRA_RESULT_DATA, Intent::class.java)
        } else {
            @Suppress("DEPRECATION")
            intent?.getParcelableExtra(EXTRA_RESULT_DATA)
        }
        if (resultCode != Activity.RESULT_OK || data == null) {
            CaptureState.update(false, "Capture permission data is missing")
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelfResult(startId)
            return START_NOT_STICKY
        }

        val mediaProjection = try {
            val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            manager.getMediaProjection(resultCode, data)
        } catch (_: RuntimeException) {
            null
        }
        if (mediaProjection == null) {
            CaptureState.update(false, "Android did not create a capture session")
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelfResult(startId)
            return START_NOT_STICKY
        }

        val metrics = screenMetrics()
        val captureThread = HandlerThread("eo2-frame-capture").also { it.start() }
        val session = CaptureSession(
            projection = mediaProjection,
            captureThread = captureThread,
            captureHandler = Handler(captureThread.looper),
            bridge = BridgeSession(Executors.newSingleThreadExecutor()),
            startId = startId,
            width = metrics.widthPixels.coerceAtLeast(1),
            height = metrics.heightPixels.coerceAtLeast(1),
            densityDpi = metrics.densityDpi.coerceAtLeast(1),
        )
        sessions.register(session)
        session.callback = object : MediaProjection.Callback() {
            override fun onStop() {
                mainHandler.post {
                    if (sessions.isCurrent(session)) {
                        stopSession(session, stopProjection = false, status = "Android capture permission ended")
                    }
                }
            }

            override fun onCapturedContentResize(width: Int, height: Int) {
                mainHandler.post {
                    resizeSession(session, width, height)
                }
            }
        }

        try {
            mediaProjection.registerCallback(session.callback!!, session.captureHandler)
            if (!startVirtualDisplay(session)) {
                throw IllegalStateException("Virtual display creation returned null")
            }
        } catch (_: RuntimeException) {
            stopSession(session, stopProjection = true, status = "Android could not initialize screen capture")
            return START_NOT_STICKY
        }

        CaptureState.update(true, "Capture active; chart recognition is unavailable, so signal remains WAIT")
        return START_NOT_STICKY
    }

    private fun hasNotificationPermission(): Boolean =
        !NotificationPermissionPolicy.requiresRuntimePermission(Build.VERSION.SDK_INT) ||
            ContextCompat.checkSelfPermission(this, android.Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED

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

    private fun screenMetrics(): DisplayMetrics {
        val metrics = DisplayMetrics()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val bounds = (getSystemService(Context.WINDOW_SERVICE) as WindowManager).currentWindowMetrics.bounds
            metrics.widthPixels = bounds.width()
            metrics.heightPixels = bounds.height()
            metrics.densityDpi = resources.displayMetrics.densityDpi
        } else {
            @Suppress("DEPRECATION")
            (getSystemService(Context.WINDOW_SERVICE) as WindowManager).defaultDisplay.getRealMetrics(metrics)
        }
        return metrics
    }

    private fun startVirtualDisplay(session: CaptureSession): Boolean {
        if (!sessions.isCurrent(session) || session.stopping.get()) return false
        val reader = createImageReader(session, session.width, session.height)
        session.imageReader = reader
        session.virtualDisplay = session.projection.createVirtualDisplay(
            "EO2 signal-only observation",
            session.width,
            session.height,
            session.densityDpi,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            reader.surface,
            null,
            session.captureHandler,
        )
        return session.virtualDisplay != null
    }

    private fun createImageReader(session: CaptureSession, width: Int, height: Int): ImageReader {
        val reader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 2)
        reader.setOnImageAvailableListener({ source ->
            val image = try {
                source.acquireLatestImage()
            } catch (_: RuntimeException) {
                null
            } ?: return@setOnImageAvailableListener
            try {
                if (!sessions.isCurrent(session) || session.stopping.get()) return@setOnImageAvailableListener
                val bytes = image.planes.firstOrNull()?.buffer?.remaining() ?: 0
                val assessment = FrameQualityGate.assess(image.width, image.height, bytes)
                if (assessment.usable) {
                    // Only dimensions cross the bridge; screenshot pixels remain local and are discarded.
                    requestPythonBridge(session, image.width, image.height)
                } else {
                    mainHandler.post {
                        if (sessions.isCurrent(session) && !session.stopping.get()) {
                            CaptureState.update(true, "Capture active; ${assessment.reason}. Signal remains WAIT.")
                        }
                    }
                }
            } finally {
                image.close()
            }
        }, session.captureHandler)
        return reader
    }

    private fun resizeSession(session: CaptureSession, width: Int, height: Int) {
        if (!sessions.isCurrent(session) || session.stopping.get() || width < 1 || height < 1) return
        if (session.width == width && session.height == height) return
        val newReader = try {
            createImageReader(session, width, height)
        } catch (_: RuntimeException) {
            stopSession(session, stopProjection = true, status = "Capture resize failed; session stopped")
            return
        }
        val oldReader = session.imageReader
        try {
            val display = session.virtualDisplay ?: throw IllegalStateException("Virtual display is unavailable")
            display.resize(width, height, session.densityDpi)
            display.setSurface(newReader.surface)
            session.imageReader = newReader
            session.width = width
            session.height = height
            oldReader?.setOnImageAvailableListener(null, null)
            oldReader?.close()
        } catch (_: RuntimeException) {
            newReader.close()
            stopSession(session, stopProjection = true, status = "Capture resize failed; session stopped")
        }
    }

    private fun requestPythonBridge(session: CaptureSession, frameWidth: Int, frameHeight: Int) {
        if (!sessions.isCurrent(session) || session.stopping.get()) return
        val bridge = session.bridge
        val now = SystemClock.elapsedRealtime()
        val lastRequestAt = bridge.lastRequestAt.get()
        if (lastRequestAt != Long.MIN_VALUE && now - lastRequestAt < BRIDGE_POLL_INTERVAL_MS) return
        if (!bridge.requestInFlight.compareAndSet(false, true)) return
        bridge.lastRequestAt.set(now)
        try {
            bridge.executor.execute {
                val status = try {
                    PythonBridgeClient().analyze(frameWidth, frameHeight)
                } catch (_: RuntimeException) {
                    "Local analysis bridge unavailable; signal remains WAIT"
                } finally {
                    bridge.requestInFlight.set(false)
                }
                mainHandler.post {
                    if (sessions.isCurrent(session) && !session.stopping.get()) {
                        CaptureState.update(true, status)
                    }
                }
            }
        } catch (_: RejectedExecutionException) {
            bridge.requestInFlight.set(false)
        }
    }

    /** Must be called on the main thread; identity and atomic guards make teardown idempotent. */
    private fun stopSession(session: CaptureSession, stopProjection: Boolean, status: String) {
        if (!sessions.finish(session)) return
        if (!session.stopping.compareAndSet(false, true)) return
        try {
            session.imageReader?.setOnImageAvailableListener(null, null)
        } catch (_: RuntimeException) {
            // It may already have been detached by Android.
        }
        try {
            session.virtualDisplay?.release()
        } catch (_: RuntimeException) {
            // It may already have been released by Android.
        }
        try {
            session.imageReader?.close()
        } catch (_: RuntimeException) {
            // It may already have been closed by Android.
        }
        try {
            session.callback?.let { session.projection.unregisterCallback(it) }
        } catch (_: RuntimeException) {
            // The projection can revoke its callback during teardown.
        }
        if (stopProjection) {
            try {
                session.projection.stop()
            } catch (_: RuntimeException) {
                // Permission revocation may have stopped it already.
            }
        }
        session.captureThread.quitSafely()
        session.bridge.executor.shutdownNow()
        session.virtualDisplay = null
        session.imageReader = null
        session.callback = null
        CaptureState.update(false, status)
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelfResult(session.startId)
    }

    override fun onDestroy() {
        sessions.current()?.let { stopSession(it, stopProjection = true, status = "Stopped") }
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
