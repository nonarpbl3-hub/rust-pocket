# CyberDeck

A small Android device dashboard with a native Rust diagnostics core.

## Current features

- Battery percentage and battery temperature (when Android exposes it)
- Available and total RAM
- Available and total internal storage
- Android version, device model, CPU ABI and runtime processor count
- Rust native runtime details through JNI
- A short CPU arithmetic benchmark implemented in Rust
- Copyable local diagnostic report

The app does not require root, does not change system settings, and does not upload telemetry.

## Architecture

- Kotlin: Android Activity, platform APIs, UI and clipboard integration
- Rust: native runtime details and CPU benchmark
- JNI: bridge between Kotlin and Rust
- Android target: ARM64 (arm64-v8a)

## Build

The GitHub Actions workflow at .github/workflows/cyberdeck-android.yml builds a debug APK for ARM64.

It uses JDK 17, Android SDK 35, NDK 27.2.12479018, Gradle 8.7 and stable Rust with cargo-ndk.

## Notes

The benchmark is a repeatable synthetic CPU workload, not a standardized device benchmark. Results vary with temperature, power mode, background load and Android scheduling. It is not a performance booster.
