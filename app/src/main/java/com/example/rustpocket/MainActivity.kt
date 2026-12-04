package com.nonarpbl3.cyberdeck

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream

class MainActivity : Activity() {
    private lateinit var status: TextView
    private val cyan = 0xFF42E4D5.toInt()
    private val dark = 0xFF0A1220.toInt()
    private val muted = 0xFF9CB0C5.toInt()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = dark
        window.navigationBarColor = dark
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 38, 24, 24)
            setBackgroundColor(dark)
        }
        root.addView(label("AETHER", 34, cyan, true))
        root.addView(label("RUST POCKET ARCHIVER", 12, muted, true))
        root.addView(label("ZIP • CREATE • EXTRACT", 17, -1, true))
        root.addView(label("Create an archive from files or extract an existing ZIP. Processing stays on your device.", 14, muted, false))
        root.addView(action("CREATE ARCHIVE").apply { setOnClickListener { pickFiles() } })
        root.addView(action("EXTRACT ARCHIVE").apply { setOnClickListener { pickArchive() } })
        status = label("READY — choose an operation", 13, cyan, false)
        root.addView(status)
        setContentView(root)
    }

    private fun label(s: String, size: Int, color: Int, bold: Boolean) =
        TextView(this).apply {
            text = s
            textSize = size.toFloat()
            setTextColor(color)
            if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
            setPadding(0, 12, 0, 18)
        }

    private fun action(s: String) = Button(this).apply {
        text = s
        textSize = 14f
        isAllCaps = false
        setTextColor(dark)
        setBackgroundColor(cyan)
        layoutParams = LinearLayout.LayoutParams(-1, 58).apply { bottomMargin = 14 }
    }

    private fun pickFiles() {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
        }
        startActivityForResult(i, 10)
    }

    private fun pickArchive() {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
        }
        startActivityForResult(i, 11)
    }

    @Deprecated("Compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (resultCode != RESULT_OK || data == null) return
        when (requestCode) {
            10 -> {
                val files = mutableListOf<Uri>()
                data.clipData?.let { clip -> for (n in 0 until clip.itemCount) files.add(clip.getItemAt(n).uri) }
                    ?: data.data?.let { files.add(it) }
                if (files.isNotEmpty()) {
                    pendingFiles = files
                    val save = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE)
                        type = "application/zip"
                        putExtra(Intent.EXTRA_TITLE, "AETHER-archive.zip")
                    }
                    startActivityForResult(save, 12)
                }
            }
            11 -> data.data?.let { extractArchive(it) }
            12 -> data.data?.let { writeArchive(it, pendingFiles) }
        }
    }

    private var pendingFiles: List<Uri> = emptyList()

    private fun writeArchive(destination: Uri, files: List<Uri>) {
        status.text = "COMPRESSING " + files.size + " FILE(S)…"
        Thread {
            try {
                contentResolver.openOutputStream(destination).use { raw ->
                    ZipOutputStream(raw!!).use { zip ->
                        files.forEachIndexed { index, uri ->
                            val name = queryName(uri) ?: ("file_" + index)
                            zip.putNextEntry(ZipEntry(name.substringAfterLast('/').substringAfterLast('\\')))
                            contentResolver.openInputStream(uri).use { input -> input!!.copyTo(zip) }
                            zip.closeEntry()
                        }
                    }
                }
                runOnUiThread { status.text = "ARCHIVE CREATED SUCCESSFULLY" }
            } catch (e: Exception) {
                runOnUiThread { status.text = "ARCHIVE FAILED: " + e.message }
            }
        }.start()
    }

    private fun extractArchive(uri: Uri) {
        Thread {
            try {
                val base = getExternalFilesDir(null) ?: filesDir
                val dir = java.io.File(base, "AETHER-extracted").apply { mkdirs() }
                var count = 0
                contentResolver.openInputStream(uri).use { input ->
                    ZipInputStream(input!!).use { zip ->
                        var entry = zip.nextEntry
                        while (entry != null) {
                            val target = java.io.File(dir, entry.name).canonicalFile
                            if (!target.path.startsWith(dir.canonicalPath + java.io.File.separator)) throw SecurityException("Unsafe archive path")
                            if (entry.isDirectory) target.mkdirs() else {
                                target.parentFile?.mkdirs()
                                target.outputStream().use { output -> zip.copyTo(output) }
                                count++
                            }
                            zip.closeEntry()
                            entry = zip.nextEntry
                        }
                    }
                }
                runOnUiThread { status.text = "EXTRACTED " + count + " FILE(S) TO " + dir.absolutePath }
            } catch (e: Exception) {
                runOnUiThread { status.text = "EXTRACTION FAILED: " + e.message }
            }
        }.start()
    }

    private fun queryName(uri: Uri): String? {
        contentResolver.query(uri, arrayOf(android.provider.OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
            if (it.moveToFirst()) return it.getString(0)
        }
        return uri.lastPathSegment
    }
}