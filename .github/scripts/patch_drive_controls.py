#!/usr/bin/env python3
from pathlib import Path
p=Path("NeonRush/app/src/main/cpp/main.cpp")
s=p.read_text(encoding="utf-8")

def sub(old,new,label,count=1):
    global s
    n=s.count(old)
    if n<count: raise SystemExit(f"{label}: expected {count} matches, got {n}")
    s=s.replace(old,new,count)

# Analog steering input replaces two discrete arrow flags.
sub("bool inL = false, inR = false, inGas = false, inBrake = false;",
    "float steerInput = 0.0f;\n    bool inGas = false, inBrake = false, inDrift = false;",
    "control state")
sub("inL = inR = inGas = inBrake = false;",
    "steerInput = 0.0f; inGas = inBrake = inDrift = false;",
    "reset controls")
sub("const float steer = (inR ? 1.0f : 0.0f) - (inL ? 1.0f : 0.0f);",
    "const float steer = steerInput;",
    "steer calculation")
sub("// Steering sign matches the on-screen LEFT/RIGHT buttons and vehicle forward axis.\n        // Positive steer is right; forward vector is (-sin(yaw),0,cos(yaw)), so yaw must decrease.\n        if (fabsf(v) > 0.7f) yaw -= steer * (0.95f + std::min(1.0f, fabsf(v) / 22.0f)) * dt;",
    "// The camera keeps a stable world heading; steering rotates the car, not the view.\n        const float driftGrip = inDrift ? 1.65f : 1.0f;\n        if (fabsf(v) > 0.7f) yaw -= steer * driftGrip * (0.95f + std::min(1.0f, fabsf(v) / 22.0f)) * dt;\n        if (inDrift && fabsf(steer) > 0.12f && fabsf(v) > 7.0f) score += fabsf(steer) * fabsf(v) * dt * 0.22f;",
    "steering and drift")

# Stable world-facing camera: car orientation changes independently.
sub("V3 carForward = {-sinf(yaw), 0.0f, cosf(yaw)};\n        V3 eye = carPos - carForward * (8.8f + spd01*1.2f) + V3{0, 5.2f, 0};",
    "V3 eye = carPos + V3{0, 5.2f, -9.4f};",
    "stable camera eye")
sub("V3 tgt = carPos + carForward * 12.0f + V3{0, 1.25f, 0};",
    "V3 tgt = carPos + V3{0, 1.25f, 13.0f};",
    "stable camera target")

# Replace arrow UI with a visible steering wheel and three pedals/buttons.
const_old = """            const float cy = HH * 0.79f, rr = 58.0f;
            float c1=HW*0.12f, c2=HW*0.34f, c3=HW*0.68f, c4=HW*0.90f;
            circle2(c1,cy,rr,{0.03f,0.05f,0.16f,0.54f},28); circle2(c1,cy,rr-8,{0.18f,0.72f,0.95f,inL?0.5f:0.20f},28);
            circle2(c2,cy,rr,{0.03f,0.05f,0.16f,0.54f},28); circle2(c2,cy,rr-8,{0.18f,0.72f,0.95f,inR?0.5f:0.20f},28);
            tri2(c1-30,cy,c1+28,cy-34,c1+28,cy+34,{1,1,1,0.92f});
            tri2(c2+30,cy,c2-28,cy-34,c2-28,cy+34,{1,1,1,0.92f});
            circle2(c3,cy,rr,{0.12f,0.04f,0.08f,0.60f},28); circle2(c3,cy,rr-8,{0.95f,0.30f,0.28f,inBrake?0.55f:0.22f},28);
            tri2(c3-24,cy-12,c3+24,cy-12,c3,cy+27,{1,1,1,0.95f});
            circle2(c4,cy,rr,{0.02f,0.08f,0.12f,0.60f},28); circle2(c4,cy,rr-8,{0.20f,0.88f,0.56f,inGas?0.58f:0.22f},28);
            tri2(c4-24,cy+14,c4+24,cy+14,c4,cy-27,{1,1,1,0.95f});
            text("LEFT", c1, HH*0.90f, 4, {0.9f,0.95f,1,0.9f});
            text("RIGHT", c2, HH*0.90f, 4, {0.9f,0.95f,1,0.9f});
            text("BRAKE", c3, HH*0.90f, 4, {1,0.82f,0.82f,0.95f});
            text("GAS", c4, HH*0.90f, 4, {0.82f,1,0.9f,0.95f});"""
const_new = """            const float cy = HH * 0.79f;
            const float wx = HW * 0.20f, wr = HH * 0.105f;
            // Steering wheel: the spoke rotates with the finger position.
            circle2(wx,cy,wr+15,{0.015f,0.025f,0.045f,0.72f},40);
            circle2(wx,cy,wr,{0.12f,0.16f,0.20f,0.96f},40);
            circle2(wx,cy,wr-12,{0.035f,0.055f,0.075f,1.0f},40);
            float wa = steerInput * 1.05f;
            float cs=cosf(wa), sn=sinf(wa);
            line2(wx-wr*0.72f*cs,cy-wr*0.72f*sn,wx+wr*0.72f*cs,cy+wr*0.72f*sn,wr*0.12f,{0.72f,0.82f,0.88f,1});
            line2(wx,cy,wx-wr*0.50f*sn,cy+wr*0.50f*cs,wr*0.11f,{0.72f,0.82f,0.88f,1});
            line2(wx,cy,wx+wr*0.50f*sn,cy-wr*0.50f*cs,wr*0.11f,{0.72f,0.82f,0.88f,1});
            circle2(wx,cy,wr*0.20f,{0.18f,0.72f,0.95f,1},24);
            text("STEER",wx,HH*0.91f,5,{0.9f,0.95f,1,0.95f});
            const float rr=HH*0.064f, bx=HW*0.57f, dx=HW*0.74f, gx=HW*0.91f;
            circle2(bx,cy,rr,{0.12f,0.04f,0.08f,0.62f},32);
            circle2(bx,cy,rr-8,{0.95f,0.30f,0.28f,inBrake?0.58f:0.22f},32);
            tri2(bx-24,cy-12,bx+24,cy-12,bx,cy+27,{1,1,1,0.95f});
            circle2(dx,cy,rr,{0.10f,0.08f,0.02f,0.65f},32);
            circle2(dx,cy,rr-8,{1.0f,0.68f,0.12f,inDrift?0.70f:0.24f},32);
            text("DRIFT",dx,cy-10,6,{1,1,1,0.98f});
            circle2(gx,cy,rr,{0.02f,0.08f,0.12f,0.62f},32);
            circle2(gx,cy,rr-8,{0.20f,0.88f,0.56f,inGas?0.62f:0.22f},32);
            tri2(gx-24,cy+14,gx+24,cy+14,gx,cy-27,{1,1,1,0.95f});
            text("BRAKE",bx,HH*0.91f,5,{1,0.82f,0.82f,0.95f});
            text("DRIFT",dx,HH*0.91f,5,{1,0.90f,0.65f,0.95f});
            text("GAS",gx,HH*0.91f,5,{0.82f,1,0.9f,0.95f});"""
sub(const_old,const_new,"steering wheel HUD")

# Clear input flags on focus loss.
sub("G.inL = G.inR = G.inGas = G.inBrake = false;",
    "G.steerInput = 0.0f; G.inGas = G.inBrake = G.inDrift = false;",
    "focus reset")

# Replace touch handler: left region is an analog horizontal steering wheel,
# right regions are brake, drift, and throttle. Supports multi-touch.
start=s.index("static int32_t onInput(android_app* app, AInputEvent* ev) {")
end=s.index("\n}\n\nvoid android_main",start)+2
handler = r'''static int32_t onInput(android_app* app, AInputEvent* ev) {
    Engine* e = (Engine*)app->userData;
    if (AInputEvent_getType(ev) != AINPUT_EVENT_TYPE_MOTION || e->w <= 0) return 0;
    int32_t act = AMotionEvent_getAction(ev);
    int a = act & AMOTION_EVENT_ACTION_MASK;
    int idxUp = -1;
    if (a == AMOTION_EVENT_ACTION_POINTER_UP)
        idxUp = (act & AMOTION_EVENT_ACTION_POINTER_INDEX_MASK) >> AMOTION_EVENT_ACTION_POINTER_INDEX_SHIFT;
    float steering = 0.0f;
    bool GAS = false, BRAKE = false, DRIFT = false;
    if (a != AMOTION_EVENT_ACTION_UP && a != AMOTION_EVENT_ACTION_CANCEL) {
        int cnt = (int)AMotionEvent_getPointerCount(ev);
        for (int i = 0; i < cnt; i++) {
            if (i == idxUp) continue;
            float px = AMotionEvent_getX(ev, i) / (float)e->w;
            float py = AMotionEvent_getY(ev, i) / (float)e->h;
            if (py < 0.55f) continue;
            if (px < 0.42f) {
                steering = clampf((px - 0.20f) / 0.16f, -1.0f, 1.0f);
            } else if (px < 0.66f) BRAKE = true;
            else if (px < 0.82f) DRIFT = true;
            else GAS = true;
        }
    }
    G.steerInput = steering;
    G.inGas = GAS; G.inBrake = BRAKE; G.inDrift = DRIFT;
    if (a == AMOTION_EVENT_ACTION_DOWN) G.onDown();
    return 1;
}'''
s=s[:start]+handler+s[end:]

p.write_text(s,encoding="utf-8")
print("Analog steering wheel, drift button, stable-heading camera and touch zones applied")
