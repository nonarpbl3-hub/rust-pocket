package com.example.rustpocket

import android.app.Activity
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.graphics.Color
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    private val handler = Handler(Looper.getMainLooper())
    private var score = 0
    private var secondsLeft = 20
    private var playing = false

    private lateinit var scoreView: TextView
    private lateinit var timerView: TextView
    private lateinit var tapButton: Button
    private lateinit var startButton: Button

    private val tick = object : Runnable {
        override fun run() {
            if (!playing) return
            secondsLeft--
            timerView.text = "Время: $secondsLeft"
            if (secondsLeft <= 0) {
                playing = false
                tapButton.isEnabled = false
                startButton.isEnabled = true
                startButton.text = "Ещё раз"
                timerView.text = "Время вышло!"
            } else {
                handler.postDelayed(this, 1000)
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(28, 28, 28, 28)
            setBackgroundColor(Color.rgb(16, 24, 40))
        }

        val title = TextView(this).apply {
            text = "НАБЕРИ МАКСИМУМ"
            textSize = 25f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
        }

        scoreView = TextView(this).apply {
            textSize = 42f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            setPadding(0, 28, 0, 8)
            text = "Очки: 0"
        }

        timerView = TextView(this).apply {
            textSize = 22f
            setTextColor(Color.LTGRAY)
            gravity = Gravity.CENTER
            text = "Время: 20"
            setPadding(0, 0, 0, 28)
        }

        tapButton = Button(this).apply {
            text = "ЖМИ!"
            textSize = 26f
            isEnabled = false
            setOnClickListener {
                if (playing) {
                    score++
                    scoreView.text = "Очки: $score"
                }
            }
        }

        startButton = Button(this).apply {
            text = "Старт"
            textSize = 18f
            setOnClickListener { startGame() }
        }

        root.addView(title)
        root.addView(scoreView)
        root.addView(timerView)
        root.addView(tapButton, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, 100
        ))
        root.addView(startButton, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, 64
        ).apply { topMargin = 20 })

        setContentView(root)
    }

    private fun startGame() {
        handler.removeCallbacks(tick)
        score = 0
        secondsLeft = 20
        playing = true
        scoreView.text = "Очки: 0"
        timerView.text = "Время: 20"
        tapButton.isEnabled = true
        startButton.isEnabled = false
        startButton.text = "Игра идёт"
        handler.postDelayed(tick, 1000)
    }

    override fun onDestroy() {
        handler.removeCallbacks(tick)
        super.onDestroy()
    }
}
