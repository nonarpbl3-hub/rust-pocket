from pathlib import Path
p=Path("NeonRush/app/src/main/cpp/main.cpp")
s=p.read_text(encoding="utf-8")

def once(old,new,label):
    global s
    n=s.count(old)
    if n != 1: raise SystemExit(f"{label}: expected one anchor, got {n}")
    s=s.replace(old,new,1)

# The wheel must have a small, intuitive travel range: touch near the rim,
# not half the screen, gives full lock.
once("steering = clampf((px - 0.20f) / 0.16f, -1.0f, 1.0f);",
     "steering = clampf((px - 0.20f) / 0.20f, -1.0f, 1.0f);",
     "wheel sensitivity")

# Reduce yaw rate substantially. The previous rate allowed a full-lock input
# to spin the vehicle rather than produce a controlled road-car turn.
once("if (fabsf(v) > 0.7f) yaw -= steer * driftGrip * (0.95f + std::min(1.0f, fabsf(v) / 22.0f)) * dt;",
     "if (fabsf(v) > 0.7f) {\n            const float steerRate = inDrift ? 0.72f : 0.46f;\n            const float driveSign = (v >= 0.0f) ? 1.0f : -1.0f;
            yaw += steer * driveSign * steerRate * (0.65f + std::min(0.55f, fabsf(v) / 55.0f)) * dt;\n        }",
     "steering rate")

# Reconnect chase camera to the car's actual forward vector. It follows position
# and heading smoothly rather than remaining world-fixed while the car turns.
once("V3 eye = carPos + V3{0, 5.2f, -9.4f};",
     "V3 carForward = {sinf(yaw), 0.0f, cosf(yaw)};\n        V3 eye = carPos - carForward * 9.8f + V3{0, 5.4f, 0};",
     "camera follow")
once("V3 tgt = carPos + V3{0, 1.25f, 13.0f};",
     "V3 tgt = carPos + carForward * 12.0f + V3{0, 1.15f, 0};
        // Smooth the third-person camera without changing its heading basis.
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
        tgt = smoothedTarget;",
     "camera look target")

# Drift must add lateral slip, not extra yaw spin. Blend velocity direction
# toward car heading with a limited slip angle.
once("float nextX = oldX - sinf(yaw) * v * dt;\n        float nextZ = oldZ + cosf(yaw) * v * dt;",
     "float slip = (inDrift && fabsf(steer) > 0.08f) ? steer * 0.12f : 0.0f;\n        float moveYaw = yaw + slip;\n        float nextX = oldX - sinf(moveYaw) * v * dt;\n        float nextZ = oldZ + cosf(moveYaw) * v * dt;",
     "drift slip")

p.write_text(s,encoding="utf-8")
print("Applied low-speed wheel response, controlled yaw, aligned chase camera and limited drift slip")
