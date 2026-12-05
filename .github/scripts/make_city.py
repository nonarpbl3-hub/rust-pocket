#!/usr/bin/env python3
"""Patch the restored Neon Rush C++ source into a low-poly free-drive city mode."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: make_city.py path/to/main.cpp")
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
s = s.replace("#include <cstdint>\n", "#include <cstdint>\n#include <cstdlib>\n", 1)
font_insert = """        case 'W': return "#...#" "#...#" "#.#.#" "##.##" "#...#";\n"""
s = s.replace("        case 'V':", font_insert + "        case 'V':", 1)

city_code = r'''
// ============================================================ procedural city ====
// World units are metres. Streets are laid out on a deterministic 120 m grid.
static const float CITY_CELL = 120.0f;
static const float CITY_ROAD_HALF = 12.0f;
struct CityBuilding { float x, z, hx, hz, height; int district, seed; };

static float cityNoise(int gx, int gz, int salt) {
    uint32_t a = (uint32_t)gx * 73856093u + (uint32_t)salt * 19349663u;
    uint32_t b = (uint32_t)gz * 83492791u + (uint32_t)salt * 2654435761u;
    return hf(a, b);
}

// 0 downtown, 1 residential, 2 industrial, 3 park.
static int cityDistrict(int gx, int gz) {
    if (abs(gx) <= 2 && abs(gz) <= 2) return 0;
    if (gx >= 5 && gz >= -3 && gz <= 4) return 2;
    if (gx <= -5 && gz >= -3 && gz <= 4) return 3;
    return 1;
}

static void cityBuildings(int gx, int gz, std::vector<CityBuilding>& out) {
    out.clear();
    const float cx = (gx + 0.5f) * CITY_CELL;
    const float cz = (gz + 0.5f) * CITY_CELL;
    const int d = cityDistrict(gx, gz);
    const int seed = (int)(hsh((uint32_t)gx, (uint32_t)gz) & 0x7fffffff);
    auto add = [&](float ox, float oz, float hx, float hz, float ht, int k) {
        out.push_back({cx + ox, cz + oz, hx, hz, ht, d, seed + k * 97});
    };
    if (d == 0) { // compact downtown towers
        add(-22, -20, 15, 17, 34 + cityNoise(gx,gz,1) * 55, 1);
        add( 22,  19, 15, 16, 27 + cityNoise(gx,gz,2) * 48, 2);
        if (cityNoise(gx,gz,3) > 0.22f) add(22, -24, 10, 10, 18 + cityNoise(gx,gz,4) * 28, 3);
    } else if (d == 2) { // industrial sheds and workshops
        add(-20, -15, 25, 25, 10 + cityNoise(gx,gz,1) * 9, 1);
        add( 23,  23, 16, 17,  9 + cityNoise(gx,gz,2) * 8, 2);
    } else if (d == 3) { // park pavilion; the rest is green space
        if (cityNoise(gx,gz,9) > 0.55f) add(0, 0, 7, 7, 4.5f, 1);
    } else { // residential and small storefronts
        add(-22, -19, 16, 17, 11 + cityNoise(gx,gz,1) * 12, 1);
        add( 22,  20, 15, 16, 10 + cityNoise(gx,gz,2) * 13, 2);
        if (cityNoise(gx,gz,3) > 0.62f) add(22, -24, 10, 10, 8 + cityNoise(gx,gz,4) * 5, 3);
    }
}

static void drawCityTree(float x, float z, float scale, int seed) {
    const V3 R={1,0,0}, U={0,1,0}, F={0,0,1};
    cur = &bSolid;
    obox({x, 1.0f*scale, z}, R,U,F, 0.28f*scale, 1.0f*scale, 0.28f*scale,
         {0.30f,0.16f,0.08f,1});
    Col leaf = (seed & 1) ? Col{0.16f,0.42f,0.25f,1} : Col{0.20f,0.50f,0.29f,1};
    V3 tip={x, 5.0f*scale, z};
    V3 a={x-2.0f*scale,2.0f*scale,z-2.0f*scale};
    V3 b={x+2.0f*scale,2.0f*scale,z-2.0f*scale};
    V3 c={x+2.0f*scale,2.0f*scale,z+2.0f*scale};
    V3 d={x-2.0f*scale,2.0f*scale,z+2.0f*scale};
    T3(a,b,tip,leaf); T3(b,c,tip,leaf); T3(c,d,tip,leaf); T3(d,a,tip,leaf);
    V3 tip2={x, 7.0f*scale, z};
    V3 a2={x-1.35f*scale,4.0f*scale,z-1.35f*scale};
    V3 b2={x+1.35f*scale,4.0f*scale,z-1.35f*scale};
    V3 c2={x+1.35f*scale,4.0f*scale,z+1.35f*scale};
    V3 d2={x-1.35f*scale,4.0f*scale,z+1.35f*scale};
    T3(a2,b2,tip2,leaf); T3(b2,c2,tip2,leaf); T3(c2,d2,tip2,leaf); T3(d2,a2,tip2,leaf);
}

static void drawCityBuilding(const CityBuilding& b) {
    const V3 R={1,0,0}, U={0,1,0}, F={0,0,1};
    Col palette[4] = {
        {0.34f,0.31f,0.43f,1}, {0.48f,0.37f,0.31f,1},
        {0.28f,0.38f,0.43f,1}, {0.39f,0.43f,0.34f,1}
    };
    Col wall = palette[b.seed & 3];
    if (b.district == 0) wall = (b.seed & 1) ? Col{0.24f,0.28f,0.38f,1} : Col{0.34f,0.29f,0.42f,1};
    if (b.district == 2) wall = {0.37f,0.34f,0.27f,1};
    const float mid = b.height * 0.5f;
    cur = &bSolid;
    obox({b.x,mid,b.z},R,U,F,b.hx,mid,b.hz,wall);
    Col roof = b.district == 0 ? Col{0.22f,0.18f,0.32f,1} : Col{0.24f,0.23f,0.25f,1};
    obox({b.x,b.height+0.18f,b.z},R,U,F,b.hx+0.25f,0.18f,b.hz+0.25f,roof,false);
    if (b.district == 2) {
        for (int n=0;n<2;n++)
            obox({b.x-7.0f+n*13.0f,b.height+0.65f,b.z},R,U,F,2.0f,0.45f,2.2f,{0.18f,0.20f,0.22f,1});
    }
    if (b.height < 7.0f) return;
    cur = &bDecal;
    const int cols = std::max(2,std::min(5,(int)(b.hx*2.0f/5.0f)));
    const int rows = std::max(2,std::min(9,(int)(b.height/4.6f)));
    for (int r=0;r<rows;r++) for (int c=0;c<cols;c++) {
        if (hf((uint32_t)b.seed + r*19u, (uint32_t)c*31u) > 0.82f) continue;
        float wx = b.x - b.hx + (c+0.5f)*(2*b.hx/cols);
        float wy = 2.1f + r*4.1f;
        if (wy+1.3f >= b.height) continue;
        Col glass = (hf((uint32_t)b.seed+r,(uint32_t)c) > 0.48f)
            ? Col{0.38f,0.78f,0.86f,0.92f} : Col{0.95f,0.69f,0.38f,0.92f};
        float zf = b.z - b.hz - 0.055f;
        Q3({wx-0.75f,wy,zf},{wx+0.75f,wy,zf},{wx+0.75f,wy+1.35f,zf},{wx-0.75f,wy+1.35f,zf},glass);
        float xf = b.x - b.hx - 0.055f;
        float wz = b.z - b.hz + (c+0.5f)*(2*b.hz/cols);
        Q3({xf,wy,wz-0.72f},{xf,wy,wz+0.72f},{xf,wy+1.35f,wz+0.72f},{xf,wy+1.35f,wz-0.72f},glass);
    }
    cur = &bSolid;
}

static bool cityBlocked(float x, float z) {
    int ix=(int)floorf(x/CITY_CELL), iz=(int)floorf(z/CITY_CELL);
    std::vector<CityBuilding> bs;
    for(int gx=ix-1;gx<=ix+1;gx++) for(int gz=iz-1;gz<=iz+1;gz++) {
        cityBuildings(gx,gz,bs);
        for(const auto& b:bs)
            if (fabsf(x-b.x) < b.hx+1.25f && fabsf(z-b.z) < b.hz+2.35f) return true;
    }
    return false;
}

static void buildCity(float playerX, float playerZ) {
    const int ix=(int)floorf(playerX/CITY_CELL), iz=(int)floorf(playerZ/CITY_CELL);
    const float xMin=(ix-3)*CITY_CELL, xMax=(ix+4)*CITY_CELL;
    const float zMin=(iz-3)*CITY_CELL, zMax=(iz+4)*CITY_CELL;
    const V3 R={1,0,0}, U={0,1,0}, F={0,0,1};
    cur = &bSolid;
    Q3({xMin,-0.15f,zMin},{xMax,-0.15f,zMin},{xMax,-0.15f,zMax},{xMin,-0.15f,zMax},{0.12f,0.24f,0.18f,1});
    for(int k=ix-3;k<=ix+3;k++) {
        float rx=k*CITY_CELL;
        Q3({rx-CITY_ROAD_HALF,0,zMin},{rx+CITY_ROAD_HALF,0,zMin},{rx+CITY_ROAD_HALF,0,zMax},{rx-CITY_ROAD_HALF,0,zMax},{0.18f,0.19f,0.22f,1});
    }
    for(int k=iz-3;k<=iz+3;k++) {
        float rz=k*CITY_CELL;
        Q3({xMin,0,rz-CITY_ROAD_HALF},{xMax,0,rz-CITY_ROAD_HALF},{xMax,0,rz+CITY_ROAD_HALF},{xMin,0,rz+CITY_ROAD_HALF},{0.18f,0.19f,0.22f,1});
    }
    std::vector<CityBuilding> bs;
    for(int gx=ix-2;gx<=ix+2;gx++) for(int gz=iz-2;gz<=iz+2;gz++) {
        cur=&bSolid;
        float bx0=gx*CITY_CELL+CITY_ROAD_HALF, bx1=(gx+1)*CITY_CELL-CITY_ROAD_HALF;
        float bz0=gz*CITY_CELL+CITY_ROAD_HALF, bz1=(gz+1)*CITY_CELL-CITY_ROAD_HALF;
        int district=cityDistrict(gx,gz);
        Col ground = district==3 ? Col{0.16f,0.34f,0.20f,1} : Col{0.34f,0.34f,0.37f,1};
        Q3({bx0,0.025f,bz0},{bx1,0.025f,bz0},{bx1,0.025f,bz1},{bx0,0.025f,bz1},ground);
        cityBuildings(gx,gz,bs);
        for(const auto& b:bs) drawCityBuilding(b);
        if (district==3) {
            for(int n=0;n<7;n++) {
                float tx=bx0+12+cityNoise(gx,gz,n+10)*(bx1-bx0-24);
                float tz=bz0+12+cityNoise(gx,gz,n+30)*(bz1-bz0-24);
                drawCityTree(tx,tz,0.72f+cityNoise(gx,gz,n+50)*0.35f,gx+gz+n);
            }
        } else if (district==1 && cityNoise(gx,gz,70)>0.55f) {
            drawCityTree(bx0+8,bz1-9,0.68f,gx-gz);
        }
        if (((gx+gz)&1)==0) {
            float lx=bx0+4, lz=bz0+5;
            cur=&bSolid;
            obox({lx,2.8f,lz},R,U,F,0.13f,2.8f,0.13f,{0.13f,0.14f,0.18f,1});
            obox({lx+0.75f,5.55f,lz},R,U,F,0.85f,0.10f,0.18f,{0.95f,0.75f,0.42f,1},false);
            glowAt({lx+0.75f,5.55f,lz},1.8f,{1.0f,0.72f,0.34f,0.25f});
        }
        if (district==1 && cityNoise(gx,gz,88)>0.66f) {
            float px=bx0+CITY_CELL*0.5f, pz=bz0+5.5f;
            drawCar(pz,-px,0,0,PALETTE[((gx-gz)%6+6)%6],false,0);
        }
    }
    cur=&bDecal;
    for(int k=ix-3;k<=ix+3;k++) {
        float rx=k*CITY_CELL;
        for(float z=zMin;z<zMax;z+=28.0f)
            Q3({rx-0.12f,0.035f,z+4},{rx+0.12f,0.035f,z+4},{rx+0.12f,0.035f,z+12},{rx-0.12f,0.035f,z+12},{0.88f,0.83f,0.62f,0.78f});
    }
    for(int k=iz-3;k<=iz+3;k++) {
        float rz=k*CITY_CELL;
        for(float x=xMin;x<xMax;x+=28.0f)
            Q3({x+4,0.035f,rz-0.12f},{x+12,0.035f,rz-0.12f},{x+12,0.035f,rz+0.12f},{x+4,0.035f,rz+0.12f},{0.88f,0.83f,0.62f,0.78f});
    }
    for(int gx=ix-2;gx<=ix+2;gx++) for(int gz=iz-2;gz<=iz+2;gz++) {
        float cx=gx*CITY_CELL, cz=gz*CITY_CELL;
        for(int n=0;n<6;n++) {
            float q=-8.0f+n*3.2f;
            Q3({cx+q,0.04f,cz-10},{cx+q+1.8f,0.04f,cz-10},{cx+q+1.8f,0.04f,cz-6},{cx+q,0.04f,cz-6},{0.9f,0.9f,0.82f,0.85f});
            Q3({cx+q,0.04f,cz+6},{cx+q+1.8f,0.04f,cz+6},{cx+q+1.8f,0.04f,cz+10},{cx+q,0.04f,cz+10},{0.9f,0.9f,0.82f,0.85f});
        }
    }
    cur=&bSolid;
}

static const char* cityDistrictName(float wx, float wz) {
    int gx=(int)floorf(wx/CITY_CELL), gz=(int)floorf(wz/CITY_CELL);
    switch(cityDistrict(gx,gz)) {
        case 0: return "DOWNTOWN";
        case 2: return "INDUSTRIAL";
        case 3: return "PARK";
        default: return "RESIDENTIAL";
    }
}
'''

marker = "// ================================================================== game ====\n"
if marker not in s:
    raise SystemExit("city insertion marker missing")
s = s.replace(marker, city_code + "\n" + marker, 1)

old_trackpos = """static V3 trackPos(float s, float lat) {
    V3 p; float h; sampleTrack(s, p, h);
    return p + rightOf(h) * lat;
}
static void basisAt(float s, float lat, float yaw, V3& P, V3& R, V3& U, V3& F) {
    V3 p; float h; sampleTrack(s, p, h);
    V3 Rh = rightOf(h);
    P = p + Rh * lat;
    F = norm(trackPos(s + 2, lat) - trackPos(s - 2, lat));
    U = norm(cross(Rh, F));
    R = norm(cross(F, U));
    if (yaw != 0) {
        float c = cosf(yaw), sn = sinf(yaw);
        V3 F2 = F * c + R * sn, R2 = R * c - F * sn;
        F = F2; R = R2;
    }
}
"""
new_trackpos = """static V3 trackPos(float s, float lat) { return {-lat, 0.0f, s}; }
static void basisAt(float s, float lat, float yaw, V3& P, V3& R, V3& U, V3& F) {
    P = {-lat, 0.0f, s};
    F = {-sinf(yaw), 0.0f, cosf(yaw)};
    U = {0.0f, 1.0f, 0.0f};
    R = {-cosf(yaw), 0.0f, -sinf(yaw)};
}
"""
if old_trackpos not in s:
    raise SystemExit("trackPos/basisAt anchor missing")
s = s.replace(old_trackpos, new_trackpos, 1)

s = s.replace("""static float curvAt(float s) {
    float ramp = sm(s / 500.0f);
    return ramp * (0.0050f * sinf(s * 0.0016f + 0.5f) + 0.0033f * sinf(s * 0.0051f + 2.0f) +
                   0.0018f * sinf(s * 0.0123f));
}
static float yAt(float s) {
    return sm(s / 700.0f) * (11.0f * sinf(s * 0.0027f) + 5.0f * sinf(s * 0.0071f + 1.0f));
}
""", """static float curvAt(float) { return 0.0f; }
static float yAt(float) { return 0.0f; }
""", 1)

s = s.replace("""    bool inL = false, inR = false, boost = false, record = false;
""", """    bool inL = false, inR = false, inGas = false, inBrake = false;
    bool boost = false, record = false;
""", 1)
s = s.replace("""    void start() {
        st = PLAY; s0 = s; tr.clear(); sp.clear();
        x = 0; vx = 0; v = 25; timeLeft = 45; nitro = 0.5f; score = 0; cpIdx = 0;
        shake = 0; spawnT = 1; yaw = 0; record = false; overT = 0;
    }
    void onDown() {
        if (st == MENU || (st == OVER && overT > 0.8f)) start();
    }
""", """    void start() {
        st = PLAY; s0 = s; tr.clear(); sp.clear();
        x = 0; vx = 0; v = 0; timeLeft = 999999.0f; nitro = 0.5f; score = 0; cpIdx = 0;
        shake = 0; spawnT = 1; yaw = 0; record = false; overT = 0;
        inL = inR = inGas = inBrake = false;
    }
    void onDown() { if (st == MENU) start(); }
""", 1)

old_update_start = """        if (st == MENU) {
            v = 52; s += v * dt;
            x = sinf(clock * 0.5f) * 3.0f; vx = cosf(clock * 0.5f) * 1.5f;
            yaw += (vx * 0.03f - yaw) * std::min(1.0f, dt * 4);
            camX += (x * 0.6f - camX) * std::min(1.0f, dt * 5);
            boostK = 0;
            return;
        }

        float steer = (inR ? 1.0f : 0.0f) - (inL ? 1.0f : 0.0f);
        if (st == PLAY) {
            boost = inL && inR && nitro > 0.02f;
            if (inL && inR) steer = 0;
            float vmax = boost ? 98.0f : 68.0f, acc = boost ? 42.0f : 20.0f;
            if (v < vmax) v = std::min(vmax, v + acc * dt); else v = std::max(vmax, v - 30 * dt);
            nitro = boost ? std::max(0.0f, nitro - 0.30f * dt) : std::min(1.0f, nitro + 0.02f * dt);
            timeLeft -= dt;
            score += v * dt * 0.5f;
            if (timeLeft <= 0) { timeLeft = 0; endGame(); }
        } else {
            steer = 0; boost = false;
            v *= expf(-0.8f * dt);
            overT += dt;
        }
        boostK += ((boost ? 1.0f : 0.0f) - boostK) * std::min(1.0f, dt * 6);

        float curv = curvAt(s);
        vx += (steer * 20.0f + curv * v * v * 0.20f) * dt;
        vx -= vx * 3.0f * dt;
        x += vx * dt;
        const float LIM = 5.9f;
        if (fabsf(x) > LIM) {
            float sg = x > 0 ? 1.0f : -1.0f;
            x = sg * LIM;
            if (vx * sg > 0) { vx = -vx * 0.4f; }
            if (st == PLAY) {
                v = std::max(12.0f, v - 38 * dt);
                shake = std::max(shake, 0.25f);
                V3 pp = trackPos(s, x + sg * 1.0f);
                sparks(pp + V3{0, 0.6f, 0}, 2, {1, 0.7f, 0.25f, 1}, 9);
            }
        }
        yaw += (steer * 0.14f + vx * 0.02f - yaw) * std::min(1.0f, dt * 8);
        s += v * dt;
        camX += (x * 0.6f - camX) * std::min(1.0f, dt * 6);

        // --- чекпоинты
        if (st == PLAY) {
            int idx = (int)((s - s0) / CP_DIST);
            if (idx > cpIdx) {
                cpIdx = idx;
                timeLeft += std::max(14.0f, 28.0f - cpIdx * 2.0f);
                score += 1000; flashCp = 2.2f;
            }
        }

        // --- трафик
        if (st == PLAY) {
            spawnT -= dt;
            if (spawnT <= 0) {
                spawnT = std::max(0.45f, 1.1f - (s - s0) * 0.00012f) * rnd(0.6f, 1.2f);
                int lane = (int)(rnd() * 4) & 3;
                float lat = -5.25f + lane * 3.5f, ns = s + 450;
                bool ok = true;
                for (auto& c : tr) if (fabsf(c.s - ns) < 45 && fabsf(c.lat - lat) < 2.5f) ok = false;
                if (ok) {
                    Traffic c; c.s = ns; c.lat = lat; c.v = rnd(26, 46); c.yaw = 0; c.vx = 0; c.spin = 0;
                    c.hitT = 0; c.minDx = 99; c.type = rnd() < 0.22f ? 1 : 0; c.col = (int)(rnd() * 6) % 6;
                    c.hit = false; c.passed = false;
                    tr.push_back(c);
                }
            }
        }
        for (auto& c : tr) {
            c.s += c.v * dt;
            if (c.hit) { c.lat += c.vx * dt; c.yaw += c.spin * dt; c.hitT += dt; continue; }
            if (st != PLAY) continue;
            float ds = c.s - s, dx = c.lat - x;
            if (fabsf(ds) < 7) c.minDx = std::min(c.minDx, fabsf(dx));
            float hl = c.type ? 3.1f : 2.3f;
            if (fabsf(ds) < hl + 1.6f && fabsf(dx) < 1.95f) {
                float sg = dx >= 0 ? 1.0f : -1.0f;
                v = std::max(8.0f, v * 0.5f); shake = 0.8f; hitFlash = 1.0f; vx = -sg * 6.0f;
                c.hit = true; c.vx = sg * rnd(10, 16); c.spin = sg * rnd(-6, -3); c.v *= 0.6f;
                sparks(trackPos(s, x) + V3{0, 0.8f, 0}, 30, {1, 0.75f, 0.3f, 1}, 14);
            } else if (!c.passed && ds < -(hl + 1.6f)) {
                c.passed = true;
                if (c.minDx < 3.9f) {
                    score += 300; nitro = std::min(1.0f, nitro + 0.18f); flashNm = 1.2f;
                }
            }
        }
        tr.erase(std::remove_if(tr.begin(), tr.end(), [&](const Traffic& c) {
            return c.s < s - 80 || c.s > s + 800 || c.hitT > 2.0f; }), tr.end());
"""
new_update_start = """        if (st == MENU) {
            v = 0; boostK = 0;
            return;
        }

        const float steer = (inR ? 1.0f : 0.0f) - (inL ? 1.0f : 0.0f);
        if (inGas && !inBrake) v = std::min(45.0f, v + 24.0f * dt);
        else if (inBrake) {
            if (v > 0.0f) v = std::max(0.0f, v - 38.0f * dt);
            else v = std::max(-12.0f, v - 13.0f * dt);
        } else v *= expf(-0.42f * dt);
        // Steering sign matches the on-screen LEFT/RIGHT buttons and vehicle forward axis.
        // Positive steer is right; forward vector is (-sin(yaw),0,cos(yaw)), so yaw must decrease.
        if (fabsf(v) > 0.7f) yaw -= steer * (0.95f + std::min(1.0f, fabsf(v) / 22.0f)) * dt;
        boost = false; boostK = 0;

        const float oldX = -x, oldZ = s;
        float nextX = oldX - sinf(yaw) * v * dt;
        float nextZ = oldZ + cosf(yaw) * v * dt;
        if (cityBlocked(nextX, nextZ)) {
            if (!cityBlocked(nextX, oldZ)) nextZ = oldZ;
            else if (!cityBlocked(oldX, nextZ)) nextX = oldX;
            else { nextX = oldX; nextZ = oldZ; v = 0; shake = std::max(shake,0.18f); }
        }
        x = -nextX; s = nextZ;
        vx = (nextX-oldX) / std::max(dt,0.001f);
        camX += (x * 0.6f - camX) * std::min(1.0f, dt * 4);
        for (auto& c : tr) { c.s += c.v * dt; if(c.hit) c.hitT += dt; }
        tr.erase(std::remove_if(tr.begin(), tr.end(), [&](const Traffic& c) { return c.hitT > 2.0f; }), tr.end());
"""
if old_update_start not in s:
    raise SystemExit("race update block anchor missing")
s = s.replace(old_update_start, new_update_start, 1)

old_camera = """        V3 eye = trackPos(s - 10.0f, camX) + V3{0, 6.4f - 0.4f * spd01, 0};
        float sk = shake * 0.22f + spd01 * 0.008f + boostK * 0.025f;
        eye = eye + V3{rnd(-1, 1) * sk, rnd(-1, 1) * sk, rnd(-1, 1) * sk};
        V3 tgt = trackPos(s + 13.0f, camX * 0.35f) + V3{0, 1.25f, 0};
"""
new_camera = """        V3 carPos = {-x, 0.0f, s};
        V3 carForward = {-sinf(yaw), 0.0f, cosf(yaw)};
        V3 eye = carPos - carForward * (10.5f + spd01*1.5f) + V3{0, 6.8f, 0};
        float sk = shake * 0.18f + spd01 * 0.006f;
        eye = eye + V3{rnd(-1, 1) * sk, rnd(-1, 1) * sk, rnd(-1, 1) * sk};
        V3 tgt = carPos + carForward * 14.0f + V3{0, 1.1f, 0};
"""
if old_camera not in s:
    raise SystemExit("camera anchor missing")
s = s.replace(old_camera, new_camera, 1)

old_world = """        // мир
        buildWorld(s, st != MENU, (int)(s0 / SEG));
        for (auto& c : tr) {
            int type = c.type;
            Col body = PALETTE[c.col];
            drawCar(c.s, c.lat, c.yaw, type, body, false, 0);
        }
"""
new_world = """        // Большой бесшовный процедурный город. Генерируются только соседние кварталы.
        buildCity(-x, s);
        for (auto& c : tr) {
            int type = c.type;
            Col body = PALETTE[c.col];
            drawCar(c.s, c.lat, c.yaw, type, body, false, 0);
        }
"""
if old_world not in s:
    raise SystemExit("world render anchor missing")
s = s.replace(old_world, new_world, 1)

old_hud = """        if (st == PLAY) {
            // время
            text("TIME", HW / 2, 18, 6, {0.8f, 0.9f, 1, 1});
            int tl = (int)ceilf(timeLeft);
            Col tc = timeLeft < 10 ? Col{1, 0.3f, 0.35f, 1} : Col{1, 1, 1, 1};
            number(tl, HW / 2, 56, 105, tc);
            // очки
            text("SCORE", 230, 18, 6, {0.8f, 0.9f, 1, 1});
            number((int)score, 230, 56, 62, {1, 1, 1, 1});
            // скорость
            int kmh = (int)(v * 3.6f);
            number(kmh, HW - 210, HH - 215, 125, boost ? Col{1, 0.7f, 0.3f, 1} : Col{0.4f, 0.95f, 1, 1});
            text("KMH", HW - 210, HH - 70, 7, {0.8f, 0.9f, 1, 1});
            // нитро
            float bx = HW / 2 - 260, by = HH - 70;
            text("NITRO", HW / 2, by - 40, 6, {1, 1, 1, 0.9f});
            quadc(bx - 5, by - 5, 530, 34, {0, 0, 0, 0.55f});
            Col nc = boost ? Col{1, 0.55f, 0.15f, 1} : Col{0.25f, 0.9f, 1, 1};
            quadc(bx, by, 520 * nitro, 24, nc);
            // подсказки-стрелки
            float ay = HH * 0.64f;
            // Visible touch pads clarify the steering zones.
            circle2(125, ay, 92, {0.02f, 0.04f, 0.12f, 0.52f}, 32);
            circle2(HW - 125, ay, 92, {0.02f, 0.04f, 0.12f, 0.52f}, 32);
            circle2(125, ay, 82, {0.18f, 0.78f, 1.0f, inL ? 0.36f : 0.16f}, 32);
            circle2(HW - 125, ay, 82, {1.0f, 0.30f, 0.78f, inR ? 0.36f : 0.16f}, 32);
            tri2(55, ay, 185, ay - 78, 185, ay + 78, {1, 1, 1, inL ? 0.95f : 0.78f});
            tri2(HW - 55, ay, HW - 185, ay - 78, HW - 185, ay + 78, {1, 1, 1, inR ? 0.95f : 0.78f});


            // вспышки
"""
new_hud = """        if (st == PLAY) {
            text(cityDistrictName(-x, s), HW * 0.5f, 22, 5, {0.9f,0.92f,1,0.95f});
            int kmh = (int)(fabsf(v) * 3.6f);
            number(kmh, HW - 155, 28, 82, {0.35f,0.92f,1,1});
            text("KMH", HW - 155, 118, 6, {0.85f,0.92f,1,1});
            const float cy = HH * 0.79f, rr = 58.0f;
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
            text("GAS", c4, HH*0.90f, 4, {0.82f,1,0.9f,0.95f});
            // вспышки
"""
if old_hud not in s:
    raise SystemExit("HUD block anchor missing")
s = s.replace(old_hud, new_hud, 1)

s = s.replace('text(cityDistrictName(-0.0f, 0.0f), HW * 0.5f, 22, 5,', 'text(cityDistrictName(-x, s), HW * 0.5f, 22, 5,', 1)
s = s.replace('''            text("NEON", HW / 2, HH * 0.07f, 26, {0.3f, 0.95f, 1, 1});
            text("RUSH", HW / 2, HH * 0.07f + 5 * 26 + 28, 26, {1, 0.4f, 0.85f, 1});
''', '''            text("NEON", HW / 2, HH * 0.07f, 26, {0.3f, 0.95f, 1, 1});
            text("CITY", HW / 2, HH * 0.07f + 5 * 26 + 18, 22, {1, 0.4f, 0.85f, 1});
''', 1)
s = s.replace('text("HOLD BOTH TO BOOST", HW / 2, HH * 0.93f, 5, {0.8f, 0.9f, 1, 0.8f});', 'text("DRIVE ANYWHERE", HW / 2, HH * 0.93f, 5, {0.8f, 0.9f, 1, 0.8f});', 1)

old_input = """    bool L = false, R = false;
    if (a != AMOTION_EVENT_ACTION_UP && a != AMOTION_EVENT_ACTION_CANCEL) {
        int cnt = (int)AMotionEvent_getPointerCount(ev);
        for (int i = 0; i < cnt; i++) {
            if (i == idxUp) continue;
            if (AMotionEvent_getX(ev, i) < e->w * 0.5f) L = true; else R = true;
        }
    }
    G.inL = L; G.inR = R;
"""
new_input = """    bool L = false, R = false, GAS = false, BRAKE = false;
    if (a != AMOTION_EVENT_ACTION_UP && a != AMOTION_EVENT_ACTION_CANCEL) {
        int cnt = (int)AMotionEvent_getPointerCount(ev);
        for (int i = 0; i < cnt; i++) {
            if (i == idxUp) continue;
            float px = AMotionEvent_getX(ev, i) / (float)e->w;
            float py = AMotionEvent_getY(ev, i) / (float)e->h;
            if (py < 0.55f) continue;
            if (px < 0.23f) L = true;
            else if (px < 0.46f) R = true;
            else if (px < 0.75f) BRAKE = true;
            else GAS = true;
        }
    }
    G.inL = L; G.inR = R; G.inGas = GAS; G.inBrake = BRAKE;
"""
if old_input not in s:
    raise SystemExit("touch input block anchor missing")
s = s.replace(old_input, new_input, 1)
s = s.replace('case APP_CMD_LOST_FOCUS: e->focus = false; G.inL = G.inR = false; break;', 'case APP_CMD_LOST_FOCUS: e->focus = false; G.inL = G.inR = G.inGas = G.inBrake = false; break;', 1)

p.write_text(s, encoding="utf-8")
print(f"Patched {p}: procedural low-poly free-drive city mode")
