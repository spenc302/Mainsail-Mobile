package com.mainsailmobile.service

import android.app.Notification
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.os.Binder
import android.os.IBinder
import android.os.PowerManager
import androidx.core.app.NotificationCompat
import com.mainsailmobile.MainsailApp
import com.mainsailmobile.R
import com.mainsailmobile.python.KlipperRunner
import com.mainsailmobile.python.MoonrakerRunner
import com.mainsailmobile.python.NginxRunner
import com.mainsailmobile.ui.MainActivity
import com.mainsailmobile.usb.UsbSerialBridge
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

class KlipperService : Service() {

    enum class State { STOPPED, STARTING, RUNNING, ERROR }

    data class ServiceStatus(
        val state: State = State.STOPPED,
        val message: String = "",
        val klipperReady: Boolean = false,
        val moonrakerReady: Boolean = false,
        val nginxReady: Boolean = false,
        val usbConnected: Boolean = false,
    )

    inner class LocalBinder : Binder() {
        fun getService(): KlipperService = this@KlipperService
    }

    companion object {
        const val ACTION_START = "com.mainsailmobile.START"
        const val ACTION_STOP  = "com.mainsailmobile.STOP"
        const val NOTIFICATION_ID = 1001
    }

    private val binder = LocalBinder()
    private val scope   = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private val _status = MutableStateFlow(ServiceStatus())
    val status: StateFlow<ServiceStatus> = _status

    private lateinit var wakeLock: PowerManager.WakeLock
    private lateinit var usbBridge: UsbSerialBridge
    private lateinit var klipperRunner: KlipperRunner
    private lateinit var moonrakerRunner: MoonrakerRunner
    private lateinit var nginxRunner: NginxRunner

    // Shared log buffer — UI subscribes to this
    private val _logLines = MutableStateFlow<List<String>>(emptyList())
    val logLines: StateFlow<List<String>> = _logLines

    override fun onCreate() {
        super.onCreate()

        val pm = getSystemService(PowerManager::class.java)
        wakeLock = pm.newWakeLock(
            PowerManager.PARTIAL_WAKE_LOCK,
            "MainsailMobile:KlipperWakeLock"
        )

        usbBridge      = UsbSerialBridge(this, ::onLog)
        klipperRunner  = KlipperRunner(this, ::onLog)
        moonrakerRunner = MoonrakerRunner(this, ::onLog)
        nginxRunner    = NginxRunner(this, ::onLog)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_START -> startStack()
            ACTION_STOP  -> stopStack()
        }
        return START_STICKY
    }

    override fun onBind(intent: Intent): IBinder = binder

    override fun onDestroy() {
        scope.cancel()
        if (wakeLock.isHeld) wakeLock.release()
        super.onDestroy()
    }

    // ─── Start / Stop ────────────────────────────────────────────────────────

    private fun startStack() {
        if (_status.value.state == State.RUNNING || _status.value.state == State.STARTING) return

        startForeground(NOTIFICATION_ID, buildNotification("Starting…"))
        wakeLock.acquire(12 * 60 * 60 * 1000L) // max 12 hours

        scope.launch {
            try {
                updateStatus(State.STARTING, "Opening USB serial port…")
                val ptyPath = usbBridge.open()
                updateStatus(State.STARTING, "USB connected → $ptyPath")

                updateStatus(State.STARTING, "Starting Klipper…")
                klipperRunner.start(ptyPath)
                updateStatus(State.STARTING, "Klipper started")

                updateStatus(State.STARTING, "Starting Moonraker…")
                moonrakerRunner.start()
                updateStatus(State.STARTING, "Moonraker started")

                updateStatus(State.STARTING, "Starting web server…")
                nginxRunner.start()

                updateStatus(State.RUNNING, "Ready — Mainsail available on your network")
                updateNotification("Klipper running")

                _status.value = _status.value.copy(
                    klipperReady   = true,
                    moonrakerReady = true,
                    nginxReady     = true,
                    usbConnected   = true,
                )

            } catch (e: Exception) {
                onLog("FATAL: ${e.message}")
                updateStatus(State.ERROR, e.message ?: "Unknown error")
                if (wakeLock.isHeld) wakeLock.release()
            }
        }
    }

    private fun stopStack() {
        scope.launch {
            updateStatus(State.STOPPED, "Stopping…")
            nginxRunner.stop()
            moonrakerRunner.stop()
            klipperRunner.stop()
            usbBridge.close()
            if (wakeLock.isHeld) wakeLock.release()
            updateStatus(State.STOPPED, "Stopped")
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
        }
    }

    // ─── Helpers ─────────────────────────────────────────────────────────────

    private fun updateStatus(state: State, message: String) {
        _status.value = _status.value.copy(state = state, message = message)
        onLog("[Service] $message")
    }

    private fun onLog(line: String) {
        val current = _logLines.value.takeLast(499).toMutableList()
        current.add(line)
        _logLines.value = current
    }

    private fun buildNotification(text: String): Notification {
        val tapIntent = PendingIntent.getActivity(
            this, 0,
            Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, MainsailApp.CHANNEL_ID_SERVICE)
            .setContentTitle("MainsailOS Mobile")
            .setContentText(text)
            .setSmallIcon(R.drawable.ic_printer)
            .setContentIntent(tapIntent)
            .setOngoing(true)
            .build()
    }

    private fun updateNotification(text: String) {
        val nm = getSystemService(android.app.NotificationManager::class.java)
        nm.notify(NOTIFICATION_ID, buildNotification(text))
    }
}
