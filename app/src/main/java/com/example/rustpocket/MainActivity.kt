package com.example.rustpocket

import android.app.Activity
import android.os.Bundle
import android.graphics.Color
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    companion object {
        init { System.loadLibrary("rustpocket") }
    }
    private external fun nativeGetCount(): Int
    private external fun nativeIncrement(): Int

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(32, 32, 32, 32)
            setBackgroundColor(Color.rgb(16, 24, 40))
        }
        val title = TextView(this).apply {
            text = "Rust Pocket"
            textSize = 30f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
        }
        val subtitle = TextView(this).apply {
            text = "A tiny Android app powered by Rust"
            textSize = 16f
            setTextColor(Color.LTGRAY)
            gravity = Gravity.CENTER
        }
        val counter = TextView(this).apply {
            textSize = 56f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            setPadding(0, 36, 0, 36)
        }
        fun refresh() { counter.text = nativeGetCount().toString() }
        val button = Button(this).apply {
            text = "Add one"
            setOnClickListener { nativeIncrement(); refresh() }
        }
        root.addView(title)
        root.addView(subtitle)
        root.addView(counter)
        root.addView(button)
        setContentView(root)
        refresh()
    }
}
