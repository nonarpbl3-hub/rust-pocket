package com.nonarpbl3.cyberdeck

import android.app.Activity
import android.app.ActivityManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.BatteryManager
import android.os.Bundle
import android.os.Environment
import android.os.StatFs
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import java.util.Locale

class MainActivity : Activity() {
    companion object {
        init { System.loadLibrary("cyberdeck") }
    }

    private external fun nativeRuntimeInfo(): String
    private external fun nativeRunBenchmark(): String

    private lateinit var batteryValue: TextView
    private lateinit var batteryDetail: TextView
    private lateinit var memoryValue: TextView
    private lateinit var memoryDetail: TextView
    private lateinit var storageValue: TextView
    private lateinit var storageDetail: TextView
    private lateinit var cpuValue: TextView
    private lateinit var cpuDetail: TextView
    private lateinit var deviceText: TextView
    private lateinit var rustText: TextView
    private lateinit var benchmarkText: TextView
    private lateinit var benchmarkButton: Button
    private var report = ""

    private val bg = Color.rgb(8, 14, 23)
    private val panelColor = Color.rgb(16, 27, 41)
    private val edge = Color.rgb(37, 57, 77)
    private val muted = Color.rgb(139, 158, 180)
    private val white = Color.rgb(232, 242, 250)
    private val cyan = Color.rgb(65, 220, 210)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg

        val scroll = ScrollView(this).apply {
            setBackgroundColor(bg)
            isFillViewport = true
        }
        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(26), dp(20), dp(28))
        }

        page.addView(label("POCKET LAB  /  ANDROID NATIVE", 11, cyan, true))
        page.addView(label("CYBERDECK", 34, white, true).apply {
            letterSpacing = 0.07f
            setPadding(0, dp(6), 0, 0)
        })
        page.addView(label("Device telemetry  •  Rust diagnostics", 14, muted).apply {
            setPadding(0, 0, 0, dp(20))
        })

        val status = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            background = rounded(panelColor, 18, edge)
            setPadding(dp(16), dp(15), dp(16), dp(15))
        }
        status.addView(View(this).apply { background = rounded(cyan, 50) },
            LinearLayout.LayoutParams(dp(9), dp(9)).apply { marginEnd = dp(12) })
        val statusLabels = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(label("LOCAL SYSTEM CHECK", 10, muted, true))
            addView(label("READY  •  NO ROOT REQUIRED", 14, white, true).apply {
                setPadding(0, dp(3), 0, 0)
            })
        }
        status.addView(statusLabels, LinearLayout.LayoutParams(0, -2, 1f))
        status.addView(label("LIVE", 11, cyan, true))
        page.addView(status, marginBottom(18))

        page.addView(section("LIVE TELEMETRY"), marginBottom(10))
        val row1 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val row2 = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(10), 0, 0)
        }

        val battery = metric("BATTERY")
        batteryValue = battery.second
        batteryDetail = battery.third
        val memory = metric("MEMORY")
        memoryValue = memory.second
        memoryDetail = memory.third
        val storage = metric("STORAGE")
        storageValue = storage.second
        storageDetail = storage.third
        val cpu = metric("CPU")
        cpuValue = cpu.second
        cpuDetail = cpu.third

        row1.addView(battery.first, weightParams())
        row1.addView(memory.first, weightParams().apply { marginStart = dp(10) })
        row2.addView(storage.first, weightParams())
        row2.addView(cpu.first, weightParams().apply { marginStart = dp(10) })
        page.addView(row1)
        page.addView(row2, marginBottom(18))

        page.addView(section("DEVICE"), marginBottom(10))
        val devicePanel = panel()
        deviceText = label("Reading device information…", 14, white)
        devicePanel.addView(deviceText)
        page.addView(devicePanel, marginBottom(18))

        page.addView(section("RUST CORE"), marginBottom(10))
        val rustPanel = panel()
        rustPanel.addView(label("NATIVE RUNTIME", 10, muted, true))
        rustText = label("Loading Rust module…", 14, white).apply {
            setPadding(0, dp(7), 0, dp(12))
        }
        rustPanel.addView(rustText)
        rustPanel.addView(View(this).apply { setBackgroundColor(edge) },
            LinearLayout.LayoutParams(-1, dp(1)).apply {
                bottomMargin = dp(13)
                topMargin = dp(3)
            })
        rustPanel.addView(label("CPU MICRO-BENCHMARK", 10, muted, true))
        benchmarkText = label("Not run yet. A short local arithmetic workload.", 12, muted).apply {
            setPadding(0, dp(6), 0, dp(12))
        }
        rustPanel.addView(benchmarkText)
        benchmarkButton = action("RUN RUST BENCHMARK")
        benchmarkButton.setOnClickListener { runBenchmark() }
        rustPanel.addView(benchmarkButton, LinearLayout.LayoutParams(-1, dp(48)))
        page.addView(rustPanel, marginBottom(18))

        val refresh = action("REFRESH TELEMETRY")
        refresh.setOnClickListener { refreshTelemetry() }
        page.addView(refresh, marginBottom(9))

        val copy = action("COPY DIAGNOSTIC REPORT", true)
        copy.setOnClickListener { copyReport() }
        page.addView(copy, marginBottom(18))

        page.addView(label(
            "CyberDeck reads standard Android device information only. It does not root the phone, change system settings, boost performance, or upload telemetry.",
            11, muted
        ).apply {
            gravity = Gravity.CENTER
            setPadding(dp(8), 0, dp(8), 0)
        })

        scroll.addView(page)
        setContentView(scroll)
        refreshTelemetry()
    }

    private fun refreshTelemetry() {
        val battery = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val level = battery?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = battery?.getIntExtra(BatteryManager.EXTRA_SCALE, -1) ?: -1
        val percent = if (level >= 0 && scale > 0) level * 100 / scale else -1
        val temp = battery?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, -1) ?: -1
        batteryValue.text = if (percent >= 0) "$percent%" else "N/A"
        batteryDetail.text = if (temp >= 0) String.format(Locale.US, "%.1f°C battery", temp / 10.0)
            else "temperature unavailable"

        val manager = getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val mem = ActivityManager.MemoryInfo()
        manager.getMemoryInfo(mem)
        memoryValue.text = formatBytes(mem.availMem)
        memoryDetail.text = "of " + formatBytes(mem.totalMem) + " RAM available"

        val stat = StatFs(Environment.getDataDirectory().absolutePath)
        val free = stat.availableBlocksLong * stat.blockSizeLong
        val total = stat.blockCountLong * stat.blockSizeLong
        storageValue.text = formatBytes(free)
        storageDetail.text = "of " + formatBytes(total) + " internal storage free"

        val cores = Runtime.getRuntime().availableProcessors()
        cpuValue.text = cores.toString()
        cpuDetail.text = android.os.Build.SUPPORTED_ABIS.firstOrNull() ?: "unknown ABI"

        deviceText.text = android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL + "\n" +
            "Android " + android.os.Build.VERSION.RELEASE + " (API " + android.os.Build.VERSION.SDK_INT + ")\n" +
            "ABI: " + android.os.Build.SUPPORTED_ABIS.joinToString()

        rustText.text = try {
            nativeRuntimeInfo()
        } catch (e: UnsatisfiedLinkError) {
            "Native Rust library unavailable: " + (e.message ?: "load error")
        }

        report = buildString {
            appendLine("CYBERDECK DIAGNOSTIC REPORT")
            appendLine("Device: " + android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL)
            appendLine("Android: " + android.os.Build.VERSION.RELEASE + " / API " + android.os.Build.VERSION.SDK_INT)
            appendLine("ABI: " + android.os.Build.SUPPORTED_ABIS.joinToString())
            appendLine("CPU threads: " + cores)
            appendLine("Battery: " + if (percent >= 0) "$percent%" else "unavailable")
            appendLine("Battery temperature: " + if (temp >= 0) (temp / 10.0).toString() + " C" else "unavailable")
            appendLine("RAM: " + formatBytes(mem.availMem) + " available / " + formatBytes(mem.totalMem) + " total")
            appendLine("Storage: " + formatBytes(free) + " free / " + formatBytes(total) + " total")
            appendLine("Rust: " + rustText.text)
            appendLine("No diagnostic data was uploaded.")
        }
    }

    private fun runBenchmark() {
        benchmarkButton.isEnabled = false
        benchmarkButton.text = "RUNNING…"
        benchmarkText.text = "Running a short CPU workload in the Rust library…"
        Thread {
            val result = try {
                nativeRunBenchmark()
            } catch (e: Throwable) {
                "Benchmark failed: " + (e.message ?: e.javaClass.simpleName)
            }
            runOnUiThread {
                benchmarkText.text = result
                benchmarkButton.isEnabled = true
                benchmarkButton.text = "RUN AGAIN"
                report += "\nRust benchmark: " + result + "\n"
            }
        }.start()
    }

    private fun copyReport() {
        refreshTelemetry()
        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText("CyberDeck report", report))
        Toast.makeText(this, "Diagnostic report copied", Toast.LENGTH_SHORT).show()
    }

    private fun metric(title: String): Triple<LinearLayout, TextView, TextView> {
        val box = panel()
        box.addView(label(title, 10, muted, true))
        val value = label("—", 25, white, true).apply {
            setPadding(0, dp(9), 0, dp(2))
        }
        val detail = label("Reading…", 10, muted)
        box.addView(value)
        box.addView(detail)
        return Triple(box, value, detail)
    }

    private fun section(value: String) = label(value, 11, cyan, true).apply {
        letterSpacing = 0.12f
    }

    private fun panel() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        background = rounded(panelColor, 18, edge)
        setPadding(dp(15), dp(15), dp(15), dp(15))
    }

    private fun label(value: String, size: Int, color: Int, bold: Boolean = false) =
        TextView(this).apply {
            text = value
            textSize = size.toFloat()
            setTextColor(color)
            if (bold) typeface = Typeface.create("sans-serif", Typeface.BOLD)
        }

    private fun action(value: String, secondary: Boolean = false) =
        Button(this).apply {
            text = value
            textSize = 12f
            isAllCaps = false
            letterSpacing = 0.05f
            setTextColor(if (secondary) white else Color.rgb(7, 23, 31))
            background = rounded(if (secondary) panelColor else cyan, 13, if (secondary) edge else cyan)
            stateListAnimator = null
        }

    private fun rounded(color: Int, radius: Int, stroke: Int = color) =
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(radius).toFloat()
            setStroke(dp(1), stroke)
        }

    private fun weightParams() = LinearLayout.LayoutParams(0, dp(112), 1f)
    private fun marginBottom(value: Int) = LinearLayout.LayoutParams(-1, -2).apply {
        bottomMargin = dp(value)
    }
    private fun formatBytes(bytes: Long): String {
        val gb = bytes / (1024.0 * 1024.0 * 1024.0)
        return if (gb >= 1.0) String.format(Locale.US, "%.1f GB", gb)
        else String.format(Locale.US, "%.0f MB", bytes / (1024.0 * 1024.0))
    }
    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
}
