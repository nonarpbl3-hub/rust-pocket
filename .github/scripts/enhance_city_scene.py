#!/usr/bin/env python3
"""Second-stage visual pass: dense blocks, four-way crossings, street furniture, traffic and daylight."""
from pathlib import Path
p=Path('NeonRush/app/src/main/cpp/main.cpp')
s=p.read_text(encoding='utf-8')

def replace_region(src, start, end, replacement):
    a=src.find(start)
    if a<0: raise SystemExit('missing start anchor: '+start[:80])
    b=src.find(end,a)
    if b<0: raise SystemExit('missing end anchor: '+end[:80])
    return src[:a]+replacement+'\n\n'+src[b:]

s=s.replace('struct CityBuilding { float x, z, hx, hz, height; int district, seed; };',
'''struct CityBuilding { float x, z, hx, hz, height; int district, seed, facing; };''',1)

city_buildings=r'''static void cityBuildings(int gx, int gz, std::vector<CityBuilding>& out) {
    out.clear();
    const float cx=(gx+0.5f)*CITY_CELL, cz=(gz+0.5f)*CITY_CELL;
    const int d=cityDistrict(gx,gz);
    const int seed=(int)(hsh((uint32_t)gx,(uint32_t)gz)&0x7fffffff);
    auto add=[&](float ox,float oz,float hx,float hz,float ht,int k,int facing) {
        out.push_back({cx+ox,cz+oz,hx,hz,ht,d,seed+k*97,facing});
    };
    if(d==0) {
        add(-26,-26,14,15,34+cityNoise(gx,gz,1)*27,1,0);
        add( 26,-26,14,15,38+cityNoise(gx,gz,2)*34,2,3);
        add(-26, 26,14,15,32+cityNoise(gx,gz,3)*32,3,1);
        add( 26, 26,14,15,36+cityNoise(gx,gz,4)*30,4,2);
    } else if(d==2) {
        add(-25,-25,17,18,12+cityNoise(gx,gz,1)*6,1,0);
        add( 25,-25,15,17,10+cityNoise(gx,gz,2)*7,2,3);
        add(-25, 25,15,17,11+cityNoise(gx,gz,3)*5,3,1);
    } else if(d==3) {
        if(cityNoise(gx,gz,9)>0.35f) add(0,0,8,8,5.5f,1,0);
    } else {
        add(-25,-25,12,13,13+cityNoise(gx,gz,1)*9,1,0);
        add( 25,-25,12,13,12+cityNoise(gx,gz,2)*10,2,3);
        add(-25, 25,12,13,11+cityNoise(gx,gz,3)*10,3,1);
        add( 25, 25,12,13,12+cityNoise(gx,gz,4)*9,4,2);
    }
}'''
s=replace_region(s,'static void cityBuildings(', 'static void drawCityTree(',city_buildings)

draw_building=r'''static void drawCityBuilding(const CityBuilding& b) {
    const float yaw=(b.facing&3)*(PI*0.5f);
    const V3 R={cosf(yaw),0,-sinf(yaw)}, U={0,1,0}, F={sinf(yaw),0,cosf(yaw)};
    const float sx=b.hx/12.0f, sz=b.hz/10.0f;
    if(b.district==0) {
        float sy=clampf(b.height/36.0f,0.95f,1.80f);
        drawCityMesh(CITY_SHOP,CITY_SHOP_N,{b.x,0,b.z},sx,sy,sz,yaw);
        obox({b.x,b.height*0.78f,b.z},R,U,F,b.hx+0.12f,0.13f,b.hz+0.12f,{0.76f,0.68f,0.56f,1},false);
        if((b.seed&3)==0) {
            for(int row=0;row<5;row++) for(int col=0;col<5;col++) {
                float lx=-b.hx+2.7f+col*(2*b.hx-5.4f)/4.0f;
                float y=7.0f+row*5.1f;
                V3 q={b.x+lx*R.x+(-b.hz-0.28f)*F.x,y,b.z+lx*R.z+(-b.hz-0.28f)*F.z};
                obox(q,R,U,F,0.82f,1.72f,0.035f,{0.14f,0.34f,0.48f,1},false);
            }
        }
        V3 signPos={b.x,5.6f,b.z};
        V3 front=signPos+F*(-b.hz-0.42f);
        obox(front,R,U,F,b.hx*0.62f,0.16f,0.52f,{0.72f,0.18f,0.14f,1},false);
        for(int n=-4;n<=4;n++) {
            V3 stripe=front+R*(n*b.hx*0.135f)+U*(-0.02f);
            obox(stripe,R,U,F,0.055f,0.17f,0.54f,{0.91f,0.83f,0.68f,1},false);
        }
    } else if(b.district==2) {
        drawCityMesh(CITY_WAREHOUSE,CITY_WAREHOUSE_N,{b.x,0,b.z},b.hx/15.0f,b.height/12.0f,b.hz/12.0f,yaw);
    } else {
        drawCityMesh(CITY_RESIDENTIAL,CITY_RESIDENTIAL_N,{b.x,0,b.z},b.hx/9.0f,b.height/23.0f,b.hz/8.0f,yaw);
        for(int floor=1;floor<=2;floor++) for(int col=-1;col<=1;col++) {
            V3 c={b.x,b.height*0.12f+floor*3.25f,b.z};
            c=c+F*(-b.hz-0.48f)+R*(col*b.hx*0.43f);
            obox(c,R,U,F,0.76f,0.055f,0.52f,{0.31f,0.34f,0.35f,1},false);
            obox(c+U*0.34f+F*(-0.48f),R,U,F,0.76f,0.045f,0.045f,{0.08f,0.12f,0.15f,1},false);
            for(int bar=-2;bar<=2;bar++) obox(c+U*0.18f+F*(-0.48f)+R*(bar*0.29f),R,U,F,0.025f,0.25f,0.025f,{0.08f,0.12f,0.15f,1},false);
        }
    }
}'''
s=replace_region(s,'static void drawCityBuilding(', 'static bool cityBlocked(',draw_building)

lod=r'''static void drawCityBuildingLod(const CityBuilding& b) {
    const float yaw=(b.facing&3)*(PI*0.5f);
    const V3 R={cosf(yaw),0,-sinf(yaw)}, U={0,1,0}, F={sinf(yaw),0,cosf(yaw)};
    Col wall=b.district==0?Col{0.40f,0.25f,0.22f,1}:Col{0.33f,0.39f,0.42f,1};
    obox({b.x,b.height*.5f,b.z},R,U,F,b.hx,b.height*.5f,b.hz,wall,false);
    obox({b.x,b.height+.18f,b.z},R,U,F,b.hx+.35f,.18f,b.hz+.35f,{0.27f,0.29f,0.31f,1},false);
    Col glass={0.16f,0.30f,0.39f,1};
    for(int row=0;row<4;row++) for(int col=-2;col<=2;col++) {
        float lx=col*b.hx*.31f, y=3.0f+row*(b.height-6.0f)/4.0f;
        V3 q={b.x+lx*R.x+(-b.hz-.05f)*F.x,y,b.z+lx*R.z+(-b.hz-.05f)*F.z};
        obox(q,R,U,F,b.hx*.075f,1.15f,.06f,glass,false);
    }
}'''
idx=s.find('static bool cityBlocked(')
if idx<0: raise SystemExit('cityBlocked insertion anchor missing')
s=s[:idx]+lod+'\n\n'+s[idx:]

build_city=r'''static void buildCity(float playerX, float playerZ) {
    const int ix=(int)floorf(playerX/CITY_CELL), iz=(int)floorf(playerZ/CITY_CELL);
    const float xMin=(ix-3)*CITY_CELL, xMax=(ix+4)*CITY_CELL;
    const float zMin=(iz-3)*CITY_CELL, zMax=(iz+4)*CITY_CELL;
    const V3 R={1,0,0}, U={0,1,0}, F={0,0,1};
    cur=&bSolid;
    Q3({xMin,-0.18f,zMin},{xMax,-0.18f,zMin},{xMax,-0.18f,zMax},{xMin,-0.18f,zMax},{0.27f,0.34f,0.28f,1});
    for(int k=ix-3;k<=ix+3;k++) {
        float rx=k*CITY_CELL;
        Q3({rx-CITY_ROAD_HALF,0,zMin},{rx+CITY_ROAD_HALF,0,zMin},{rx+CITY_ROAD_HALF,0,zMax},{rx-CITY_ROAD_HALF,0,zMax},{0.22f,0.23f,0.25f,1});
    }
    for(int k=iz-3;k<=iz+3;k++) {
        float rz=k*CITY_CELL;
        Q3({xMin,0,rz-CITY_ROAD_HALF},{xMax,0,rz-CITY_ROAD_HALF},{xMax,0,rz+CITY_ROAD_HALF},{xMin,0,rz+CITY_ROAD_HALF},{0.22f,0.23f,0.25f,1});
    }
    std::vector<CityBuilding> bs;
    for(int gx=ix-2;gx<=ix+2;gx++) for(int gz=iz-2;gz<=iz+2;gz++) {
        const float bx0=gx*CITY_CELL+CITY_ROAD_HALF, bx1=(gx+1)*CITY_CELL-CITY_ROAD_HALF;
        const float bz0=gz*CITY_CELL+CITY_ROAD_HALF, bz1=(gz+1)*CITY_CELL-CITY_ROAD_HALF;
        const int d=cityDistrict(gx,gz);
        cur=&bSolid;
        Col ground=d==3?Col{0.22f,0.39f,0.24f,1}:Col{0.48f,0.48f,0.47f,1};
        Q3({bx0,0.025f,bz0},{bx1,0.025f,bz0},{bx1,0.025f,bz1},{bx0,0.025f,bz1},ground);
        const Col sidewalk={0.62f,0.62f,0.59f,1}, curb={0.74f,0.73f,0.68f,1};
        Q3({bx0,0.045f,bz0},{bx1,0.045f,bz0},{bx1,0.045f,bz0+6},{bx0,0.045f,bz0+6},sidewalk);
        Q3({bx0,0.045f,bz1-6},{bx1,0.045f,bz1-6},{bx1,0.045f,bz1},{bx0,0.045f,bz1},sidewalk);
        Q3({bx0,0.045f,bz0+6},{bx0+6,0.045f,bz0+6},{bx0+6,0.045f,bz1-6},{bx0,0.045f,bz1-6},sidewalk);
        Q3({bx1-6,0.045f,bz0+6},{bx1,0.045f,bz0+6},{bx1,0.045f,bz1-6},{bx1-6,0.045f,bz1-6},sidewalk);
        obox({(bx0+bx1)*.5f,.14f,bz0+0.13f},R,U,F,(bx1-bx0)*.5f,.12f,.15f,curb,false);
        obox({(bx0+bx1)*.5f,.14f,bz1-.13f},R,U,F,(bx1-bx0)*.5f,.12f,.15f,curb,false);
        obox({bx0+.13f,.14f,(bz0+bz1)*.5f},R,U,F,.15f,.12f,(bz1-bz0)*.5f,curb,false);
        obox({bx1-.13f,.14f,(bz0+bz1)*.5f},R,U,F,.15f,.12f,(bz1-bz0)*.5f,curb,false);
        cityBuildings(gx,gz,bs);
        for(const auto& b:bs) {
            float dx=b.x-playerX, dz=b.z-playerZ;
            if(dx*dx+dz*dz < 190.0f*190.0f) drawCityBuilding(b);
            else drawCityBuildingLod(b);
        }
        if(d==3) {
            for(int n=0;n<13;n++) {
                float tx=bx0+9+cityNoise(gx,gz,n+10)*(bx1-bx0-18);
                float tz=bz0+9+cityNoise(gx,gz,n+30)*(bz1-bz0-18);
                drawCityTree(tx,tz,0.78f+cityNoise(gx,gz,n+50)*0.38f,gx+gz+n);
            }
            cur=&bDecal;
            Q3({bx0+10,.06f,(bz0+bz1)*.5f-2},{bx1-10,.06f,(bz0+bz1)*.5f-2},{bx1-10,.06f,(bz0+bz1)*.5f+2},{bx0+10,.06f,(bz0+bz1)*.5f+2},{0.72f,0.68f,0.57f,1});
        } else {
            for(int n=0;n<2;n++) {
                float tx=n==0?bx0+8:bx1-8, tz=bz0+13+cityNoise(gx,gz,n+80)*(bz1-bz0-26);
                drawCityTree(tx,tz,0.58f,gx-gz+n);
                cur=&bSolid;
                obox({tx,.27f,tz},R,U,F,.72f,.25f,.72f,{0.39f,0.38f,0.34f,1},false);
            }
            if(((gx+gz)&1)==0) {
                float px=bx0+10,pz=bz0+8;
                cur=&bSolid;
                obox({px,.52f,pz},R,U,F,1.3f,.12f,.42f,{0.39f,0.22f,0.13f,1},false);
                obox({px,.28f,pz},R,U,F,1.1f,.12f,.12f,{0.12f,0.14f,0.16f,1},false);
                for(float dx:{-1.0f,1.0f}) obox({px+dx,.25f,pz},R,U,F,.08f,.25f,.08f,{0.12f,0.14f,0.16f,1},false);
            }
        }
        if(((gx+gz)&1)==0) {
            float lx=bx0+4.0f,lz=bz0+4.5f;
            cur=&bSolid;
            drawCityMesh(CITY_LAMP,CITY_LAMP_N,{lx,0,lz},1,1,1,(gx&1)?PI:0);
            glowAt({lx+1.1f,5.8f,lz},1.1f,{1.0f,0.82f,0.52f,0.16f});
        }
        for(int side=-1;side<=1;side+=2) {
            float px=side<0?bx0+2.0f:bx1-2.0f;
            obox({px,.52f,bz0+3},R,U,F,.12f,.52f,.12f,{0.82f,0.58f,0.20f,1},false);
        }
    }
    for(int gx=ix-2;gx<=ix+2;gx++) for(int gz=iz-2;gz<=iz+2;gz++) {
        const float cx=gx*CITY_CELL, cz=gz*CITY_CELL;
        if(((gx+gz)&1)==0) {
            drawCityMesh(CITY_SIGNAL,CITY_SIGNAL_N,{cx+CITY_ROAD_HALF+3.5f,0,cz+CITY_ROAD_HALF+3.5f},.75f,.75f,.75f,PI);
            drawCityMesh(CITY_SIGNAL,CITY_SIGNAL_N,{cx-CITY_ROAD_HALF-3.5f,0,cz-CITY_ROAD_HALF-3.5f},.75f,.75f,.75f,0);
        }
        cur=&bDecal;
        for(int n=-5;n<=5;n++) {
            float q=n*1.85f;
            Q3({cx+q-.58f,.055f,cz-17},{cx+q+.58f,.055f,cz-17},{cx+q+.58f,.055f,cz-13},{cx+q-.58f,.055f,cz-13},{0.88f,0.87f,0.81f,1});
            Q3({cx+q-.58f,.055f,cz+13},{cx+q+.58f,.055f,cz+13},{cx+q+.58f,.055f,cz+17},{cx+q-.58f,.055f,cz+17},{0.88f,0.87f,0.81f,1});
            Q3({cx-17,.055f,cz+q-.58f},{cx-13,.055f,cz+q-.58f},{cx-13,.055f,cz+q+.58f},{cx-17,.055f,cz+q+.58f},{0.88f,0.87f,0.81f,1});
            Q3({cx+13,.055f,cz+q-.58f},{cx+17,.055f,cz+q-.58f},{cx+17,.055f,cz+q+.58f},{cx+13,.055f,cz+q+.58f},{0.88f,0.87f,0.81f,1});
        }
        Q3({cx-11,.06f,cz-12.3f},{cx+11,.06f,cz-12.3f},{cx+11,.06f,cz-11.8f},{cx-11,.06f,cz-11.8f},{0.91f,0.89f,0.82f,1});
        Q3({cx-11,.06f,cz+11.8f},{cx+11,.06f,cz+11.8f},{cx+11,.06f,cz+12.3f},{cx-11,.06f,cz+12.3f},{0.91f,0.89f,0.82f,1});
    }
    for(int k=ix-3;k<=ix+3;k++) {
        float rx=k*CITY_CELL;
        for(float z=zMin;z<zMax;z+=24.0f) for(float lane:{-4.0f,4.0f})
            Q3({rx+lane-.07f,.045f,z+4},{rx+lane+.07f,.045f,z+4},{rx+lane+.07f,.045f,z+12},{rx+lane-.07f,.045f,z+12},{0.83f,0.82f,0.75f,.95f});
    }
    for(int k=iz-3;k<=iz+3;k++) {
        float rz=k*CITY_CELL;
        for(float x=xMin;x<xMax;x+=24.0f) for(float lane:{-4.0f,4.0f})
            Q3({x+4,.045f,rz+lane-.07f},{x+12,.045f,rz+lane-.07f},{x+12,.045f,rz+lane+.07f},{x+4,.045f,rz+lane+.07f},{0.83f,0.82f,0.75f,.95f});
    }
    cur=&bSolid;
}'''
s=replace_region(s,'static void buildCity(', 'static const char* cityDistrictName(',build_city)

traffic=r'''static void drawCityTraffic(float playerOffset, float playerZ) {
    drawCar(playerZ+5.0f,playerOffset+4.4f,0,0,{0.95f,0.68f,0.08f,1},false,0);
    drawCar(playerZ+38.0f,playerOffset-3.8f,PI,0,{0.20f,0.48f,0.70f,1},false,0);
    drawCar(playerZ+82.0f,playerOffset+3.7f,0,1,{0.78f,0.80f,0.82f,1},false,0);
    drawCar(playerZ+124.0f,playerOffset-3.6f,PI,0,{0.16f,0.19f,0.24f,1},false,0);
}'''
pos=s.find('static const char* cityDistrictName(')
if pos<0: raise SystemExit('missing cityDistrictName for traffic insertion')
s=s[:pos]+traffic+'\n\n'+s[pos:]

s=s.replace('Col top = {0.02f, 0.01f, 0.10f, 1}, mid = {0.20f, 0.05f, 0.36f, 1}, hz = {0.55f, 0.14f, 0.50f, 1};',
'''Col top = {0.30f, 0.49f, 0.70f, 1}, mid = {0.48f, 0.65f, 0.78f, 1}, hz = {0.72f, 0.75f, 0.73f, 1};''',1)
s=s.replace('quadV(0, hy, HW, HH - hy + 1, hz, {0.12f, 0.03f, 0.22f, 1});','quadV(0, hy, HW, HH - hy + 1, hz, {0.68f, 0.71f, 0.69f, 1});',1)
s=s.replace('for (int k = 0; k < 80; k++) {','for (int k = 0; k < 0; k++) {',1)
s=s.replace('float r = 150;','float r = 92;',1)
s=s.replace('circle2(sx, sy, r * 2.8f, {1, 0.3f, 0.5f, 0.10f}, 32);','circle2(sx, sy, r * 2.8f, {1, 0.88f, 0.64f, 0.05f}, 32);',1)
s=s.replace('circle2(sx, sy, r * 1.9f, {1, 0.35f, 0.5f, 0.14f}, 32);','circle2(sx, sy, r * 1.9f, {1, 0.91f, 0.72f, 0.08f}, 32);',1)
s=s.replace('circle2(sx, sy, r * 1.35f, {1, 0.45f, 0.5f, 0.2f}, 32);','circle2(sx, sy, r * 1.35f, {1, 0.95f, 0.80f, 0.10f}, 32);',1)
s=s.replace('Col c = {1.0f, 0.95f - 0.7f * t0, 0.35f + 0.2f * t0, 1};','Col c = {1.0f, 0.94f - 0.08f * t0, 0.72f + 0.12f * t0, 1};',1)
s=s.replace('Col ct = layer == 0 ? Col{0.33f, 0.09f, 0.45f, 1} : Col{0.15f, 0.04f, 0.27f, 1};','Col ct = layer == 0 ? Col{0.38f, 0.47f, 0.55f, 1} : Col{0.28f, 0.38f, 0.47f, 1};',1)
s=s.replace('Col cb = layer == 0 ? Col{0.55f, 0.14f, 0.5f, 1} : Col{0.40f, 0.10f, 0.45f, 1};','Col cb = layer == 0 ? Col{0.58f, 0.65f, 0.68f, 1} : Col{0.47f, 0.56f, 0.62f, 1};',1)

s=s.replace('float s = 30, x = 0, vx = 0, v = 50, yaw = 0, clock = 0, timeLeft = 40, nitro = 0.5f, score = 0;',
            'float s = 78, x = 0, vx = 0, v = 0, yaw = 0, clock = 0, timeLeft = 999999, nitro = 0.5f, score = 0;',1)
s=s.replace('x = 0; vx = 0; v = 0; timeLeft = 999999.0f;', 'x = 0; vx = 0; v = 0; s = 78; timeLeft = 999999.0f;',1)
s=s.replace('V3 eye = carPos - carForward * (10.5f + spd01*1.5f) + V3{0, 6.8f, 0};',
            'V3 eye = carPos - carForward * (8.8f + spd01*1.2f) + V3{0, 5.2f, 0};',1)
s=s.replace('V3 tgt = carPos + carForward * 14.0f + V3{0, 1.1f, 0};',
            'V3 tgt = carPos + carForward * 12.0f + V3{0, 1.25f, 0};',1)
s=s.replace('buildCity(-x, s);\n        for (auto& c : tr) {', 'buildCity(-x, s);\n        drawCityTraffic(x, s);\n        for (auto& c : tr) {',1)
s=s.replace('drawCar(s, x, st == OVER ? yaw : yaw, 0, {0.12f, 0.8f, 1.0f, 1}, true, boostK);',
'''drawCityMesh(CITY_CAR,CITY_CAR_N,{-x,0,s},1.0f,1.0f,1.0f,yaw);
        cur=&bDecal;
        Q3({-x-1.25f,.035f,s-2.35f},{-x+1.25f,.035f,s-2.35f},{-x+1.25f,.035f,s+2.25f},{-x-1.25f,.035f,s+2.25f},{0.015f,0.018f,0.022f,.50f});
        cur=&bSolid;''',1)
s=s.replace('glClearColor(0.55f, 0.14f, 0.5f, 1);','glClearColor(0.69f, 0.75f, 0.80f, 1);',1)
s=s.replace('const float fogc[3] = {0.55f, 0.14f, 0.50f}, black[3] = {0, 0, 0};',
            'const float fogc[3] = {0.69f, 0.75f, 0.80f}, black[3] = {0, 0, 0};',1)

p.write_text(s,encoding='utf-8')
print('Enhanced city density, architectural detail, road layout, traffic, daylight and chase camera')
