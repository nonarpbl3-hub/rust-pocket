package com.nonarpbl3.aether

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.DataOutputStream

class MainActivity : Activity() {
    companion object {
        private const val PICK_FILES = 10
        private const val SAVE_ARCHIVE = 11
        private const val PICK_ARCHIVE = 20
        private const val PICK_FOLDER = 21
        private const val BUNDLE_MAGIC = 0x4145424E
        private const val BUNDLE_VERSION = 1
        private const val MAX_BYTES = 48 * 1024 * 1024
        private const val MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
        private const val MAX_FILES = 256
        init { System.loadLibrary("aether") }
    }

    private external fun nativeCompress(data: ByteArray): ByteArray
    private external fun nativeDecompress(data: ByteArray): ByteArray
    private external fun nativeRuntimeInfo(): String

    private lateinit var status: TextView
    private lateinit var runtime: TextView
    private var pendingOutput: ByteArray? = null
    private var pendingOutputName = "AETHER-archive.aeth"
    private var pendingEntries: List<Pair<String, ByteArray>> = emptyList()

    private val pageBackground = 0xFF08121F.toInt()
    private val panel = 0xFF14243A.toInt()
    private val outline = 0xFF29435D.toInt()
    private val cyan = 0xFF51E2D5.toInt()
    private val white = 0xFFEAF2FA.toInt()
    private val muted = 0xFF9CB0C5.toInt()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = pageBackground
        window.navigationBarColor = pageBackground

        val scroll = ScrollView(this).apply {
            setBackgroundColor(pageBackground)
            isFillViewport = true
        }
        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22), dp(30), dp(22), dp(28))
        }

        page.addView(label("AETHER", 38, cyan, true))
        page.addView(label("CONTEXT-MIXING ARCHIVER", 12, muted, true))
        page.addView(label(
            "Lossless experimental compression built around a native Rust prediction engine.",
            14, white, false
        ).apply { setPadding(0, dp(12), 0, dp(20)) })

        val engineCard = card()
        engineCard.addView(label("AETHER CM ENGINE", 11, cyan, true))
        runtime = label("Loading native Rust engine…", 13, white, false)
        engineCard.addView(runtime)
        page.addView(engineCard, bottom(18))

        page.addView(label("ARCHIVE OPERATIONS", 11, cyan, true), bottom(8))
        page.addView(action("CREATE AETHER ARCHIVE", false).apply {
            setOnClickListener { chooseFiles() }
        }, bottom(10))
        page.addView(action("EXTRACT AETHER ARCHIVE", true).apply {
            setOnClickListener { chooseArchive() }
        }, bottom(18))

        val statusCard = card()
        statusCard.addView(label("STATUS", 10, muted, true))
        status = label("READY — select files to begin", 14, white, false)
        statusCard.addView(status)
        page.addView(statusCard, bottom(18))

        page.addView(label(
            "FORMAT  AETH v1    •    LOSSLESS    •    ARM64",
            10, muted, true
        ).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(4), 0, 0)
        })

        scroll.addView(page)
        setContentView(scroll)

        runtime.text = try {
            nativeRuntimeInfo()
        } catch (error: Throwable) {
            "Rust engine unavailable: " + (error.message ?: error.javaClass.simpleName)
        }
    }

    private fun chooseFiles() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
        }
        startActivityForResult(intent, PICK_FILES)
    }

    private fun chooseArchive() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
        }
        startActivityForResult(intent, PICK_ARCHIVE)
    }

    @Deprecated("Using the Activity result API for broad Android compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (resultCode != RESULT_OK || data == null) {
            if (requestCode == SAVE_ARCHIVE || requestCode == PICK_FOLDER) {
                pendingOutput = null
                pendingEntries = emptyList()
            }
            return
        }

        when (requestCode) {
            PICK_FILES -> {
                val uris = mutableListOf<Uri>()
                data.clipData?.let { clip ->
                    for (index in 0 until clip.itemCount) uris.add(clip.getItemAt(index).uri)
                } ?: data.data?.let { uris.add(it) }
                if (uris.isNotEmpty()) compressFiles(uris)
            }
            SAVE_ARCHIVE -> data.data?.let { savePendingArchive(it) }
            PICK_ARCHIVE -> data.data?.let { decompressArchive(it) }
            PICK_FOLDER -> data.data?.let { extractEntriesTo(it) }
        }
    }

    private fun compressFiles(uris: List<Uri>) {
        status.text = "READING " + uris.size + " FILE(S)…"
        Thread {
            try {
                if (uris.size > MAX_FILES) throw IllegalArgumentException("Select no more than " + MAX_FILES + " files")
                var remaining = MAX_BYTES
                val files = uris.map { uri ->
                    val name = safeName(displayName(uri) ?: "file.bin")
                    val bytes = readLimited(uri, remaining)
                    remaining -= bytes.size
                    Pair(name, bytes)
                }
                val bundle = encodeBundle(files)
                runOnUiThread { status.text = "AETHER CM IS COMPRESSING " + files.size + " FILE(S)…" }
                val archive = nativeCompress(bundle)
                pendingOutput = archive
                pendingOutputName = if (files.size == 1) files[0].first + ".aeth" else "AETHER-archive.aeth"
                runOnUiThread {
                    status.text = "COMPRESSED " + files.size + " FILE(S) • " +
                        humanSize(bundle.size) + " → " + humanSize(archive.size) +
                        "\nChoose where to save the .aeth archive."
                    val save = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE)
                        type = "application/octet-stream"
                        putExtra(Intent.EXTRA_TITLE, pendingOutputName)
                    }
                    startActivityForResult(save, SAVE_ARCHIVE)
                }
            } catch (error: Throwable) {
                runOnUiThread { status.text = "COMPRESSION FAILED: " + (error.message ?: error.javaClass.simpleName) }
            }
        }.start()
    }

    private fun savePendingArchive(uri: Uri) {
        val bytes = pendingOutput ?: return
        status.text = "SAVING AETHER ARCHIVE…"
        Thread {
            try {
                contentResolver.openOutputStream(uri, "w").use { output ->
                    output ?: throw IllegalStateException("Cannot open destination")
                    output.write(bytes)
                    output.flush()
                }
                pendingOutput = null
                runOnUiThread { status.text = "ARCHIVE SAVED • " + humanSize(bytes.size) }
            } catch (error: Throwable) {
                runOnUiThread { status.text = "SAVE FAILED: " + (error.message ?: error.javaClass.simpleName) }
            }
        }.start()
    }

    private fun decompressArchive(uri: Uri) {
        status.text = "READING AETHER ARCHIVE…"
        Thread {
            try {
                val archive = readLimited(uri, MAX_ARCHIVE_BYTES)
                runOnUiThread { status.text = "AETHER CM IS DECODING…" }
                val decoded = nativeDecompress(archive)
                val entries = decodeBundle(decoded)
                pendingEntries = entries
                runOnUiThread {
                    status.text = "VERIFIED ARCHIVE • " + entries.size + " FILE(S)\nChoose a destination folder."
                    val folder = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
                    startActivityForResult(folder, PICK_FOLDER)
                }
            } catch (error: Throwable) {
                runOnUiThread { status.text = "EXTRACTION FAILED: " + (error.message ?: error.javaClass.simpleName) }
            }
        }.start()
    }

    private fun extractEntriesTo(treeUri: Uri) {
        val entries = pendingEntries
        if (entries.isEmpty()) return
        status.text = "EXTRACTING " + entries.size + " FILE(S)…"
        Thread {
            try {
                val rootId = DocumentsContract.getTreeDocumentId(treeUri)
                val root = DocumentsContract.buildDocumentUriUsingTree(treeUri, rootId)
                var written = 0
                for ((name, bytes) in entries) {
                    val outputUri = DocumentsContract.createDocument(
                        contentResolver, root, "application/octet-stream", safeName(name)
                    ) ?: throw IllegalStateException("Could not create " + name)
                    contentResolver.openOutputStream(outputUri, "w").use { output ->
                        output ?: throw IllegalStateException("Could not write " + name)
                        output.write(bytes)
                        output.flush()
                    }
                    written++
                }
                pendingEntries = emptyList()
                runOnUiThread { status.text = "EXTRACTION COMPLETE • " + written + " FILE(S) RESTORED" }
            } catch (error: Throwable) {
                runOnUiThread { status.text = "EXTRACTION FAILED: " + (error.message ?: error.javaClass.simpleName) }
            }
        }.start()
    }

    private fun encodeBundle(files: List<Pair<String, ByteArray>>): ByteArray {
        if (files.isEmpty() || files.size > MAX_FILES) throw IllegalArgumentException("Invalid file count")
        val output = ByteArrayOutputStream()
        DataOutputStream(output).use { data ->
            data.writeInt(BUNDLE_MAGIC)
            data.writeShort(BUNDLE_VERSION)
            data.writeInt(files.size)
            val names = HashSet<String>()
            for ((rawName, bytes) in files) {
                var name = safeName(rawName)
                val base = name.substringBeforeLast('.', name)
                val extension = if (name.contains('.')) "." + name.substringAfterLast('.') else ""
                var suffix = 2
                while (!names.add(name.lowercase())) {
                    name = base + "_" + suffix + extension
                    suffix++
                }
                data.writeUTF(name)
                data.writeInt(bytes.size)
                data.write(bytes)
            }
        }
        val result = output.toByteArray()
        if (result.size > MAX_BYTES) throw IllegalArgumentException("Selected files exceed the 48 MiB app limit")
        return result
    }

    private fun decodeBundle(bytes: ByteArray): List<Pair<String, ByteArray>> {
        DataInputStream(ByteArrayInputStream(bytes)).use { data ->
            if (data.readInt() != BUNDLE_MAGIC) throw IllegalArgumentException("Unknown AETHER payload")
            if (data.readUnsignedShort() != BUNDLE_VERSION) throw IllegalArgumentException("Unsupported bundle version")
            val count = data.readInt()
            if (count !in 1..MAX_FILES) throw IllegalArgumentException("Invalid file count in archive")
            val entries = ArrayList<Pair<String, ByteArray>>(count)
            var total = 0L
            repeat(count) {
                val name = safeName(data.readUTF())
                val size = data.readInt()
                if (size < 0 || size > MAX_BYTES || size > data.available()) {
                    throw IllegalArgumentException("Invalid file length in archive")
                }
                total += size.toLong()
                if (total > MAX_BYTES) throw IllegalArgumentException("Archive exceeds app safety limit")
                val content = ByteArray(size)
                data.readFully(content)
                entries.add(Pair(name, content))
            }
            if (data.available() != 0) throw IllegalArgumentException("Unexpected trailing data in archive")
            return entries
        }
    }

    private fun readLimited(uri: Uri, limit: Int): ByteArray {
        val output = ByteArrayOutputStream()
        contentResolver.openInputStream(uri).use { input ->
            input ?: throw IllegalStateException("Cannot open selected file")
            val buffer = ByteArray(16 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                if (output.size() + count > limit) {
                    throw IllegalArgumentException("File exceeds the " + humanSize(limit) + " app limit")
                }
                output.write(buffer, 0, count)
            }
        }
        return output.toByteArray()
    }

    private fun displayName(uri: Uri): String? {
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) return cursor.getString(0)
        }
        return uri.lastPathSegment
    }

    private fun safeName(value: String): String {
        val clean = value.substringAfterLast('/').substringAfterLast('\\')
            .filter { it >= ' ' && it != '/' && it != '\\' && it != ':' }
            .take(180)
            .trim()
        return clean.ifBlank { "file.bin" }
    }

    private fun humanSize(size: Int): String {
        if (size < 1024) return size.toString() + " B"
        val kb = size / 1024.0
        if (kb < 1024) return String.format(java.util.Locale.US, "%.1f KiB", kb)
        return String.format(java.util.Locale.US, "%.2f MiB", kb / 1024.0)
    }

    private fun card() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(16), dp(15), dp(16), dp(15))
        background = android.graphics.drawable.GradientDrawable().apply {
            setColor(panel)
            cornerRadius = dp(16).toFloat()
            setStroke(dp(1), outline)
        }
    }

    private fun label(value: String, size: Int, color: Int, bold: Boolean) =
        TextView(this).apply {
            text = value
            textSize = size.toFloat()
            setTextColor(color)
            if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
            setPadding(0, dp(4), 0, dp(4))
        }

    private fun action(value: String, secondary: Boolean) = Button(this).apply {
        text = value
        textSize = 13f
        isAllCaps = false
        setTextColor(if (secondary) white else pageBackground)
        setBackgroundColor(if (secondary) panel else cyan)
        stateListAnimator = null
        layoutParams = LinearLayout.LayoutParams(-1, dp(56))
    }

    private fun bottom(value: Int) = LinearLayout.LayoutParams(-1, -2).apply {
        bottomMargin = dp(value)
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
}
