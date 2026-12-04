package com.nonarpbl3.skyrimlauncher

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    private external fun nativeValidatePackage(packageName: String): String
    private external fun nativeCoreInfo(): String

    companion object {
        private const val GAME_PACKAGE = "com.tj.skyrim"
        init { System.loadLibrary("skyrim_launcher") }
    }

    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = Color.rgb(12, 17, 28)
        window.navigationBarColor = Color.rgb(12, 17, 28)
        buildScreen()
        refreshStatus()
    }

    private fun buildScreen() {
        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(28, 38, 28, 28)
            setBackgroundColor(Color.rgb(12, 17, 28))
        }
        val title = TextView(this).apply {
            text = "SKYRIM"
            textSize = 34f
            setTextColor(Color.rgb(225, 231, 241))
            gravity = Gravity.CENTER
        }
        val subtitle = TextView(this).apply {
            text = "RUST ANDROID LAUNCHER"
            textSize = 12f
            letterSpacing = 0.18f
            setTextColor(Color.rgb(125, 166, 205))
            gravity = Gravity.CENTER
            setPadding(0, 4, 0, 34)
        }
        status = TextView(this).apply {
            textSize = 14f
            setTextColor(Color.rgb(210, 218, 230))
            setPadding(16, 18, 16, 18)
            setBackgroundColor(Color.rgb(24, 34, 51))
        }
        val check = actionButton("ПРОВЕРИТЬ ИГРУ") { refreshStatus() }
        val launch = actionButton("ЗАПУСТИТЬ SKYRIM") { launchGame() }
        val files = actionButton("ФАЙЛЫ ИГРЫ") {
            val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
            try { startActivityForResult(intent, 71) } catch (_: Exception) {
                status.text = "Системный выбор папки недоступен на этом устройстве."
            }
        }
        val note = TextView(this).apply {
            text = "Лаунчер не изменяет APK игры и не обходит её защиту. Выбор папки пока используется для следующего этапа проверки ресурсов."
            textSize = 12f
            setTextColor(Color.rgb(143, 153, 170))
            setPadding(4, 20, 4, 0)
        }

        page.addView(title, ViewGroup.LayoutParams(-1, -2))
        page.addView(subtitle, ViewGroup.LayoutParams(-1, -2))
        page.addView(status, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = 18 })
        page.addView(check)
        page.addView(launch)
        page.addView(files)
        page.addView(note)
        setContentView(page)
    }

    private fun actionButton(label: String, action: () -> Unit): Button =
        Button(this).apply {
            text = label
            setTextColor(Color.WHITE)
            setOnClickListener { action() }
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = 10 }
        }

    private fun refreshStatus() {
        val rust = nativeCoreInfo()
        val validation = nativeValidatePackage(GAME_PACKAGE)
        val installed = try {
            packageManager.getApplicationInfo(GAME_PACKAGE, 0)
            true
        } catch (_: Exception) { false }

        status.text = buildString {
            appendLine(rust)
            appendLine(validation)
            append(if (installed) "Статус: Skyrim найдена (com.tj.skyrim)." else
                "Статус: игра не найдена. Установи порт или проверь package ID.")
        }
    }

    private fun launchGame() {
        val validation = nativeValidatePackage(GAME_PACKAGE)
        if (!validation.startsWith("Имя пакета корректно")) {
            status.text = validation
            return
        }
        val launchIntent = packageManager.getLaunchIntentForPackage(GAME_PACKAGE)
        if (launchIntent == null) {
            status.text = "Не найдено приложение $GAME_PACKAGE. Сначала установи совместимый Android-порт."
            return
        }
        try {
            startActivity(launchIntent)
        } catch (e: ActivityNotFoundException) {
            status.text = "Android не смог открыть экран игры: ${e.localizedMessage}"
        } catch (e: SecurityException) {
            status.text = "Запуск запрещён Android: ${e.localizedMessage}"
        }
    }

    @Deprecated("Deprecated by Android; retained for compatibility with the document picker result")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 71 && resultCode == RESULT_OK) {
            val uri: Uri? = data?.data
            if (uri != null) {
                try {
                    contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    status.text = "Папка выбрана. Следующий этап — Rust-проверка игровых ресурсов.\n$uri"
                } catch (e: Exception) {
                    status.text = "Папка выбрана, но разрешение сохранить не удалось: ${e.localizedMessage}"
                }
            }
        }
    }
}
