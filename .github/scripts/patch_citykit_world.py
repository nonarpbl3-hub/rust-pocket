#!/usr/bin/env python3
"""Use the CC0 city kit for the streamed world and lay roads on its 2m tile grid."""
from pathlib import Path

p = Path("NeonRush/app/src/main/cpp/main.cpp")
s = p.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one anchor, got {n}")
    s = s.replace(old, new, 1)

def replace_region(start, end, replacement, label):
    global s
    a = s.find(start)
    if a < 0:
        raise SystemExit(f"{label}: missing start anchor")
    b = s.find(end, a + len(start))
    if b < 0:
        raise SystemExit(f"{label}: missing end anchor")
    s = s[:a] + replacement + "\n\n" + s[b:]

replace_once(
    "static const float CITY_ROAD_HALF = 12.0f;",
    "static const float CITY_ROAD_HALF = 15.0f;",
    "30m CC0 road tile footprint",
)

road_helper = r'''
static void drawCityRoadTiles(int ix, int iz) {
    constexpr float tileScale = 15.0f; // GLB road tiles cover exactly 2 x 2 units.
    cur = &bSolid;
    // Four-way intersections.
    for (int gx = ix - 2; gx <= ix + 2; ++gx) {
        for (int gz = iz - 2; gz <= iz + 2; ++gz) {
            drawCityMesh(CITY_ROAD_CROSS, CITY_ROAD_CROSS_N,
                         {gx * CITY_CELL, 0.0f, gz * CITY_CELL},
                         tileScale, tileScale, tileScale);
        }
    }
    // Three 30m tiles fill each 120m block between adjacent intersections.
    for (int roadX = ix - 2; roadX <= ix + 2; ++roadX) {
        for (int cellZ = iz - 2; cellZ <= iz + 1; ++cellZ) {
            for (int segment = 0; segment < 3; ++segment) {
                const float z = cellZ * CITY_CELL + (segment + 1) * 30.0f;
                const bool zebra = (segment == 1) && (((roadX + cellZ) & 1) == 0);
                const CityMeshV* mesh = zebra ? CITY_ROAD_CROSSWALK : CITY_ROAD_STRAIGHT;
                const int count = zebra ? CITY_ROAD_CROSSWALK_N : CITY_ROAD_STRAIGHT_N;
                drawCityMesh(mesh, count, {roadX * CITY_CELL, 0.0f, z},
                             tileScale, tileScale, tileScale);
            }
        }
    }
    // Same straight/crosswalk tiles rotated 90 degrees for east-west streets.
    for (int roadZ = iz - 2; roadZ <= iz + 2; ++roadZ) {
        for (int cellX = ix - 2; cellX <= ix + 1; ++cellX) {
            for (int segment = 0; segment < 3; ++segment) {
                const float x = cellX * CITY_CELL + (segment + 1) * 30.0f;
                const bool zebra = (segment == 1) && (((roadZ + cellX) & 1) == 0);
                const CityMeshV* mesh = zebra ? CITY_ROAD_CROSSWALK : CITY_ROAD_STRAIGHT;
                const int count = zebra ? CITY_ROAD_CROSSWALK_N : CITY_ROAD_STRAIGHT_N;
                drawCityMesh(mesh, count, {x, 0.0f, roadZ * CITY_CELL},
                             tileScale, tileScale, tileScale, PI * 0.5f);
            }
        }
    }
}
'''
replace_once(
    "static void drawCityTree(float x, float z, float scale, int seed) {",
    road_helper + "\nstatic void drawCityTree(float x, float z, float scale, int seed) {",
    "insert modular CC0 road tile renderer",
)

replace_region(
    "static void drawCityTree(float x, float z, float scale, int seed) {",
    "static void drawCityBuilding(const CityBuilding& b) {",
    r'''static void drawCityTree(float x, float z, float scale, int seed) {
    if (seed & 1) {
        drawCityMesh(CITY_TREE, CITY_TREE_N, {x, 0.0f, z}, scale, scale, scale);
    } else {
        drawCityMesh(CITY_TREE_ALT, CITY_TREE_ALT_N, {x, 0.0f, z}, scale, scale, scale);
    }
}''',
    "replace procedural trees with kit vegetation",
)

replace_region(
    "static void drawCityBuilding(const CityBuilding& b) {",
    "static void drawCityBuildingLod(const CityBuilding& b) {",
    r'''static void drawCityBuilding(const CityBuilding& b) {
    const float yaw = (b.facing & 3) * (PI * 0.5f);
    if (b.district == 0) {
        const int variant = abs(b.seed) % 3;
        const float sx = b.hx / 9.0f, sy = b.height / 24.0f, sz = b.hz / 9.0f;
        if (variant == 0) {
            drawCityMesh(CITY_OFFICE, CITY_OFFICE_N, {b.x, 0.0f, b.z}, sx, sy, sz, yaw);
        } else if (variant == 1) {
            drawCityMesh(CITY_HOTEL, CITY_HOTEL_N, {b.x, 0.0f, b.z}, sx, sy, sz, yaw);
        } else {
            drawCityMesh(CITY_SHOP, CITY_SHOP_N, {b.x, 0.0f, b.z},
                         b.hx / 6.0f, b.height / 9.0f, b.hz / 6.0f, yaw);
        }
    } else if (b.district == 2) {
        drawCityMesh(CITY_WAREHOUSE, CITY_WAREHOUSE_N, {b.x, 0.0f, b.z},
                     b.hx / 15.0f, b.height / 12.0f, b.hz / 12.0f, yaw);
    } else {
        if (b.height < 16.0f && (abs(b.seed) % 3) == 0) {
            drawCityMesh(CITY_HOUSE, CITY_HOUSE_N, {b.x, 0.0f, b.z},
                         b.hx / 6.0f, b.height / 9.0f, b.hz / 6.0f, yaw);
        } else {
            drawCityMesh(CITY_RESIDENTIAL, CITY_RESIDENTIAL_N, {b.x, 0.0f, b.z},
                         b.hx / 9.0f, b.height / 23.0f, b.hz / 8.0f, yaw);
        }
    }
}''',
    "replace generated building proxies with CC0 architecture",
)

replace_once(
    """            for(int n=0;n<13;n++) {
                float tx=bx0+9+cityNoise(gx,gz,n+10)*(bx1-bx0-18);
                float tz=bz0+9+cityNoise(gx,gz,n+30)*(bz1-bz0-18);
                drawCityTree(tx,tz,0.78f+cityNoise(gx,gz,n+50)*0.38f,gx+gz+n);
            }""",
    """            drawCityMesh(CITY_PARK, CITY_PARK_N,
                         {(bx0 + bx1) * 0.5f, 0.0f, (bz0 + bz1) * 0.5f},
                         1.0f, 1.0f, 1.0f);""",
    "use full park kit model",
)

replace_region(
    "static void drawCityTraffic(float playerOffset, float playerZ) {",
    "static const char* cityDistrictName(",
    r'''static void drawCityTraffic(float playerOffset, float playerZ) {
    // Kit vehicles are converted to the game's +Z-forward convention at import.
    drawCityMesh(CITY_TAXI, CITY_TAXI_N, {-playerOffset - 4.4f, 0.0f, playerZ + 5.0f}, 1, 1, 1);
    drawCityMesh(CITY_BUS, CITY_BUS_N, {-playerOffset + 3.8f, 0.0f, playerZ + 38.0f}, 1, 1, 1, PI);
    drawCityMesh(CITY_CAR, CITY_CAR_N, {-playerOffset - 3.7f, 0.0f, playerZ + 82.0f}, 1, 1, 1);
    drawCityMesh(CITY_TAXI, CITY_TAXI_N, {-playerOffset + 3.6f, 0.0f, playerZ + 124.0f}, 1, 1, 1, PI);
}''',
    "use city kit cars, taxi and bus for traffic",
)

# The asset pack's road meshes contain their own dashed centre line and zebra
# markings. Remove the old procedural line strips so they do not z-fight.
old_markings = r'''    for(int k=ix-3;k<=ix+3;k++) {
        float rx=k*CITY_CELL;
        for(float z=zMin;z<zMax;z+=24.0f) for(float lane:{-4.0f,4.0f})
            Q3({rx+lane-.07f,.045f,z+4},{rx+lane+.07f,.045f,z+4},{rx+lane+.07f,.045f,z+12},{rx+lane-.07f,.045f,z+12},{0.83f,0.82f,0.75f,.95f});
    }
    for(int k=iz-3;k<=iz+3;k++) {
        float rz=k*CITY_CELL;
        for(float x=xMin;x<xMax;x+=24.0f) for(float lane:{-4.0f,4.0f})
            Q3({x+4,.045f,rz+lane-.07f},{x+12,.045f,rz+lane-.07f},{x+12,.045f,rz+lane+.07f},{x+4,.045f,rz+lane+.07f},{0.83f,0.82f,0.75f,.95f});
    }
'''
replace_once(old_markings, "", "remove duplicate procedural road markings")

build_at = s.find("static void buildCity(")
vector_at = s.find("    std::vector<CityBuilding> bs;", build_at)
if build_at < 0 or vector_at < 0:
    raise SystemExit("place CC0 road network: buildCity insertion point missing")
vector_marker = "    std::vector<CityBuilding> bs;"
s = s[:vector_at] + s[vector_at:].replace(
    vector_marker,
    "    drawCityRoadTiles(ix, iz);\n" + vector_marker,
    1,
)

p.write_text(s, encoding="utf-8")
print("Integrated CC0 buildings, parks, street furniture, vehicles and modular asphalt road tiles")
