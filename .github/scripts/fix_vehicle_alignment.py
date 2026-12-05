from pathlib import Path

p = Path("NeonRush/app/src/main/cpp/main.cpp")
s = p.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one anchor, got {n}")
    s = s.replace(old, new, 1)

# Keep the steering input centred on the visible wheel and give the finger a
# useful travel range without making full lock twitchy.
once(
    "steering = clampf((px - 0.20f) / 0.085f, -1.0f, 1.0);",
    "steering = clampf((px - 0.20f) / 0.20f, -1.0f, 1.0);",
    "wheel sensitivity",
)

# The rendered car and movement vector use forward=(sin(yaw), 0, cos(yaw)).
# Positive steering therefore increments yaw. Reverse steering is inverted.
once(
    "if (fabsf(v) > 0.7f) yaw -= steer * driftGrip * (0.95f + std::min(1.0f, fabsf(v) / 22.0f)) * dt;",
    """if (fabsf(v) > 0.7f) {
            const float steerRate = inDrift ? 0.72f : 0.46f;
            const float driveSign = (v >= 0.0f) ? 1.0f : -1.0f;
            yaw += steer * driveSign * steerRate * (0.65f + std::min(0.55f, fabsf(v) / 55.0f)) * dt;
        }""",
    "steering direction and rate",
)

# Camera is always positioned behind the exact forward vector used by the car.
once(
    "V3 eye = carPos + V3{0, 5.2f, -9.4f};",
    """V3 carForward = {sinf(yaw), 0.0f, cosf(yaw)};
        V3 eye = carPos - carForward * 9.8f + V3{0, 5.4f, 0};""",
    "camera follow",
)

# Smooth the camera's position and look target to remove abrupt snaps.
once(
    "V3 tgt = carPos + V3{0, 1.25f, 13.0f};",
    """V3 tgt = carPos + carForward * 12.0f + V3{0, 1.15f, 0};
        static bool chaseCameraReady = false;
        static V3 smoothedEye{}, smoothedTarget{};
        if (!chaseCameraReady) {
            smoothedEye = eye;
            smoothedTarget = tgt;
            chaseCameraReady = true;
        } else {
            const float cameraEase = 1.0f - expf(-dt * 7.0f);
            smoothedEye.x += (eye.x - smoothedEye.x) * cameraEase;
            smoothedEye.y += (eye.y - smoothedEye.y) * cameraEase;
            smoothedEye.z += (eye.z - smoothedEye.z) * cameraEase;
            smoothedTarget.x += (tgt.x - smoothedTarget.x) * cameraEase;
            smoothedTarget.y += (tgt.y - smoothedTarget.y) * cameraEase;
            smoothedTarget.z += (tgt.z - smoothedTarget.z) * cameraEase;
        }
        eye = smoothedEye;
        tgt = smoothedTarget;""",
    "camera look target and smoothing",
)

# Drift adds a small, bounded velocity slip instead of extra body rotation.
once(
    "float nextX = oldX - sinf(yaw) * v * dt;\n        float nextZ = oldZ + cosf(yaw) * v * dt;",
    """float slip = (inDrift && fabsf(steer) > 0.08f) ? steer * 0.12f : 0.0f;
        float moveYaw = yaw + slip;
        float nextX = oldX - sinf(moveYaw) * v * dt;
        float nextZ = oldZ + cosf(moveYaw) * v * dt;""",
    "drift slip",
)

p.write_text(s, encoding="utf-8")
print("Aligned steering, vehicle movement, reverse response and smooth chase camera")
