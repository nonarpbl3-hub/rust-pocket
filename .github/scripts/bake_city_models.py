#!/usr/bin/env python3
"""Generate low-poly city meshes and bake them into the custom GLES batch renderer."""
from pathlib import Path
import numpy as np
import trimesh

ROOT=Path("NeonRush/app/src/main")
OUT=ROOT/"cpp"/"city_models_generated.h"
assets={}
def build(name):
    parts=[]
    def box(c,e,col):
        m=trimesh.creation.box(extents=e); m.apply_translation(c)
        m.visual.face_colors=np.tile(np.array([*col,255],dtype=np.uint8),(len(m.faces),1)); parts.append(m)
    def cyl(c,r,h,col,sections=10,axis="y"):
        m=trimesh.creation.cylinder(radius=r,height=h,sections=sections)
        if axis=="y": m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        elif axis=="x": m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,1,0]))
        m.apply_translation(c); m.visual.face_colors=np.tile(np.array([*col,255],dtype=np.uint8),(len(m.faces),1)); parts.append(m)
    def cone(c,r,h,col,sections=7):
        m=trimesh.creation.cone(radius=r,height=h,sections=sections)
        m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        m.apply_translation(c); m.visual.face_colors=np.tile(np.array([*col,255],dtype=np.uint8),(len(m.faces),1)); parts.append(m)
    if name=="shop":
        box((0,9.6,0),(18,19.2,16),(158,64,42)); box((0,2,-8.25),(17.5,4,0.35),(20,28,36))
        for x in [-7,-4.5,-2,2,4.5,7]:
            box((x,2,-8.5),(.13,3.5,.18),(180,190,185))
        for floor in range(3):
            y=6.5+floor*3.8
            for x in [-6.5,-2.2,2.2,6.5]:
                box((x,y,-8.16),(1.4,2.1,.12),(35,86,111) if (floor+x)%2 else (220,158,82))
                box((x,y-1.2,-8.24),(1.7,.12,.18),(224,205,165))
            box((0,y-1.8,-8.18),(18,.2,.35),(220,205,165))
        box((0,4.3,-8.8),(17.8,.5,.8),(42,55,62)); box((0,4.8,-9.1),(16.8,.18,.9),(176,42,35))
        for x in [-4.5,4.5]:
            box((x,9,-9.0),(3.2,.18,1.8),(75,82,78))
            for dx in np.linspace(-1.5,1.5,7): box((x+dx,9.4,-9.8),(.07,.8,.07),(38,48,48))
        box((0,19.5,0),(18.8,.5,16.8),(224,211,177))
    elif name=="residential":
        box((0,5.8,0),(14,11.6,12),(48,111,108))
        for floor,y in enumerate([2.5,5.8,9.1]):
            box((0,y-1.3,-6.18),(14.2,.18,.3),(164,72,50))
            for x in [-4.5,-1.5,1.5,4.5]:
                box((x,y,-6.18),(1.2,1.9,.14),(224,164,88) if (floor+int(x))%3==0 else (31,70,91))
            if floor>0:
                for x in [-3,3]:
                    box((x,y-.7,-6.9),(2.1,.15,1.2),(130,132,124))
                    box((x,y-.2,-7.5),(2.1,.08,.08),(35,43,45))
                    for dx in [-.9,-.45,0,.45,.9]: box((x+dx,y-.45,-7.5),(.06,.5,.06),(35,43,45))
        box((0,12,0),(14.7,.4,12.7),(224,211,177))
    elif name=="warehouse":
        box((0,4.5,0),(24,9,20),(103,108,105))
        for x in np.arange(-11,11.1,.8): box((x,4.5,-10.15),(.08,8,.2),(64,75,78))
        box((0,3,-10.35),(7.4,5.4,.18),(24,29,34))
        for y in np.arange(.7,5.6,.45): box((0,y,-10.45),(7.1,.06,.1),(170,180,175))
        box((0,5.9,-10.4),(8,.4,.25),(223,166,42))
        box((0,9.3,0),(24.8,.5,20.8),(55,64,67))
    elif name=="tree":
        cyl((0,1.2,0),.27,2.4,(105,67,38),7); cone((0,3.2,0),1.7,3.1,(45,116,58))
        cone((0,4.5,0),1.25,2.7,(65,145,67)); cone((0,5.7,0),.8,2.2,(85,160,75))
    elif name=="lamp":
        cyl((0,3.2,0),.12,6.4,(42,50,58),10); cyl((0,.2,0),.34,.4,(110,112,108),10)
        box((.65,6.25,0),(1.5,.12,.12),(48,57,65)); box((1.25,6.08,0),(.72,.24,.52),(52,63,70))
        box((1.25,5.94,-.01),(.56,.05,.38),(255,210,130))
    elif name=="signal":
        box((0,.12,0),(.75,.24,.75),(52,57,62)); cyl((0,4.3,0),.13,8.3,(50,55,60),12)
        box((1.6,8.15,0),(3.35,.16,.16),(50,55,60)); box((3.05,7.4,0),(.84,2.35,.75),(25,30,34))
        for y,c in [(8.08,(210,35,35)),(7.42,(235,165,35)),(6.76,(45,190,85))]: cyl((3.05,y,-.42),.25,.12,c,16,"z")
    elif name=="car":
        box((0,.72,0),(1.95,.55,3.8),(205,66,48)); box((0,1.42,.05),(1.55,.8,1.9),(33,67,86))
        box((0,1.92,.05),(1.3,.16,1.65),(190,56,43))
        for x in [-.99,.99]:
            for z in [-1.2,1.2]:
                cyl((x,.55,z),.47,.28,(22,24,27),12,"x"); cyl((x*1.02,.55,z),.22,.3,(165,174,177),12,"x")
        box((0,.55,-1.95),(1.8,.25,.16),(28,31,35)); box((0,.85,-2.0),(.9,.22,.08),(235,226,192))
    assets[name]=parts
for name in ["shop","residential","warehouse","tree","lamp","signal","car"]: build(name)

lines=["// Generated low-poly city meshes; baked from modular source assets.","struct CityMeshV { float x,y,z,r,g,b; };"]
for name,parts in assets.items():
    rows=[]
    for mesh in parts:
        # Read generated meshes directly; copying face visuals pulls scipy unnecessarily.
        verts=np.asarray(mesh.vertices); faces=np.asarray(mesh.faces)
        fc=np.asarray(mesh.visual.face_colors)
        for fi,face in enumerate(faces):
            color=fc[fi] if len(fc)==len(faces) else np.array([180,180,180,255])
            rgb=[max(0,min(255,int(v)))/255.0 for v in color[:3]]
            for vi in face:
                x,y,z=verts[vi]; rows.append((x,y,z,*rgb))
    lines.append(f"static const CityMeshV CITY_{name.upper()}[] = {{")
    lines.extend("{"+",".join(f"{v:.5f}f" for v in row)+"}," for row in rows)
    lines.append("};")
    lines.append(f"static constexpr int CITY_{name.upper()}_N = {len(rows)};")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
print("Baked city meshes:",{k:sum(len(m.faces) for m in v) for k,v in assets.items()},"triangles; header",OUT.stat().st_size)
