from pathlib import Path
p=Path("NeonRush/app/src/main/cpp/main.cpp")
s=p.read_text(encoding="utf-8")
anchor="static void Q3(V3 a, V3 b, V3 c, V3 d, Col col) { T3(a, b, c, col); T3(a, c, d, col); }"
assert anchor in s
s=s.replace(anchor,anchor+"\n\n#include \"city_models_generated.h\"\n\nstatic void drawCityMesh(const CityMeshV* mesh, int count, V3 pos, float sx, float sy, float sz, float yaw=0.0f) {\n    const float cs=cosf(yaw), sn=sinf(yaw);\n    cur=&bSolid;\n    for(int i=0;i+2<count;i+=3) {\n        V3 v[3]; Col c[3];\n        for(int k=0;k<3;k++) { const CityMeshV& a=mesh[i+k]; float x=a.x*sx, z=a.z*sz; v[k]={pos.x+x*cs+z*sn,pos.y+a.y*sy,pos.z-x*sn+z*cs}; c[k]={a.r,a.g,a.b,1}; }\n        T3(v[0],v[1],v[2],{(c[0].r+c[1].r+c[2].r)/3,(c[0].g+c[1].g+c[2].g)/3,(c[0].b+c[1].b+c[2].b)/3,1});\n    }\n}\n")
start=s.index("static void drawCityTree(")
end=s.index("static bool cityBlocked(",start)
replacement="""static void drawCityTree(float x, float z, float scale, int seed) {
    (void)seed;
    drawCityMesh(CITY_TREE, CITY_TREE_N, {x,0,z}, scale, scale, scale);
}

static void drawCityBuilding(const CityBuilding& b) {
    float yaw = ((b.seed & 1) ? 0.0f : PI);
    if (b.district == 0) {
        float sx=std::min(1.0f,b.hx/10.0f), sz=std::min(1.0f,b.hz/9.0f);
        float sy=clampf(b.height/19.2f,1.0f,2.7f);
        drawCityMesh(CITY_SHOP,CITY_SHOP_N,{b.x,0,b.z},sx,sy,sz,yaw);
    } else if (b.district == 2) {
        drawCityMesh(CITY_WAREHOUSE,CITY_WAREHOUSE_N,{b.x,0,b.z},
                     std::min(1.0f,b.hx/13.0f),clampf(b.height/9.0f,0.9f,1.4f),
                     std::min(1.0f,b.hz/11.0f),yaw);
    } else {
        drawCityMesh(CITY_RESIDENTIAL,CITY_RESIDENTIAL_N,{b.x,0,b.z},
                     std::min(1.0f,b.hx/8.0f),clampf(b.height/11.6f,0.9f,1.5f),
                     std::min(1.0f,b.hz/7.0f),yaw);
    }
}

"""
s=s[:start]+replacement+s[end:]
# Replace old streetlamp box with model
old="""            obox({lx,2.8f,lz},R,U,F,0.13f,2.8f,0.13f,{0.13f,0.14f,0.18f,1});
            obox({lx+0.75f,5.55f,lz},R,U,F,0.85f,0.10f,0.18f,{0.95f,0.75f,0.42f,1},false);
            glowAt({lx+0.75f,5.55f,lz},1.8f,{1.0f,0.72f,0.34f,0.25f});"""
new="""            drawCityMesh(CITY_LAMP,CITY_LAMP_N,{lx,0,lz},1,1,1,(gx&1)?PI:0);
            glowAt({lx+1.25f,5.95f,lz},1.8f,{1.0f,0.72f,0.34f,0.25f});"""
assert old in s
s=s.replace(old,new)
# Replace traffic cars with detailed model
old="drawCar(pz,-px,0,0,PALETTE[((gx-gz)%6+6)%6],false,0);"
new="drawCityMesh(CITY_CAR,CITY_CAR_N,{px,0,pz},1,1,1,((gx+gz)&1)?PI:0);"
assert old in s
s=s.replace(old,new)
# Add traffic signals near selected intersections, facing across road
marker="    cur=&bDecal;\n    for(int k=ix-3;k<=ix+3;k++) {"
assert marker in s
signals="""    // Reusable detailed traffic signal models at selected intersections.
    cur=&bSolid;
    for(int gx=ix-2;gx<=ix+2;gx++) for(int gz=iz-2;gz<=iz+2;gz++) {
        if (((gx+gz)&1)!=0) continue;
        float sx=gx*CITY_CELL+CITY_ROAD_HALF+3.5f;
        float sz=gz*CITY_CELL+CITY_ROAD_HALF+3.5f;
        drawCityMesh(CITY_SIGNAL,CITY_SIGNAL_N,{sx,0,sz},0.75f,0.75f,0.75f,PI);
    }
"""
s=s.replace(marker,signals+marker)
p.write_text(s,encoding="utf-8")
print("Integrated baked meshes: buildings, hatchbacks, trees, lamps, traffic signals")
