#!/usr/bin/env python3
"""Bake detailed low-poly urban props into flat-shaded GLES2 vertex arrays."""
from pathlib import Path
import numpy as np
import trimesh

OUT=Path("NeonRush/app/src/main/cpp/city_models_generated.h")
class B:
    def __init__(self): self.parts=[]
    def box(self,c,e,col,rot=0.0):
        m=trimesh.creation.box(extents=e)
        if rot:
            T=trimesh.transformations.rotation_matrix(rot,[0,1,0]); T[:3,3]=np.array(c)-T[:3,:3]@np.array(c); m.apply_transform(T)
        m.apply_translation(c)
        base=np.array(col,dtype=float); base=base/255.0 if base.max()>1 else base
        shades=[]
        for n in m.face_normals: shades.append(np.clip(base*(1.0 if n[1]>.5 else (.78 if abs(n[0])>.5 else .88)),0,1))
        m.visual.face_colors=np.column_stack([np.asarray(shades)*255,np.full(len(shades),255)]).astype(np.uint8)
        self.parts.append(m)
    def cyl(self,c,r,h,col,n=10,axis="y"):
        m=trimesh.creation.cylinder(radius=r,height=h,sections=n)
        if axis=="y": m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        elif axis=="x": m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,1,0]))
        m.apply_translation(c); color=np.array(col,dtype=np.uint8)
        m.visual.face_colors=np.tile(np.array([*color,255],dtype=np.uint8),(len(m.faces),1)); self.parts.append(m)
    def cone(self,c,r,h,col,n=7):
        m=trimesh.creation.cone(radius=r,height=h,sections=n)
        m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0])); m.apply_translation(c)
        color=np.array(col,dtype=np.uint8); m.visual.face_colors=np.tile(np.array([*color,255],dtype=np.uint8),(len(m.faces),1)); self.parts.append(m)
    def finish(self): return trimesh.util.concatenate(self.parts)

def win_front(b,x,y,z,w,h,frame,glass):
    b.box((x,y,z-.045),(w+.22,h+.22,.18),frame)
    b.box((x,y,z-.155),(w-.16,h-.16,.07),glass)
    b.box((x,y,z-.205),(.055,h-.22,.06),(115,145,157))
    b.box((x,y-h/2-.19,z-.17),(w+.34,.13,.34),(188,177,156))
def win_side(b,x,y,z,w,h,frame,glass):
    b.box((x-.045,y,z),(.18,h+.22,w+.22),frame)
    b.box((x-.155,y,z),(.07,h-.16,w-.16),glass)
    b.box((x-.205,y,z),(.06,h-.22,.055),(115,145,157))
    b.box((x-.17,y-h/2-.19,z),(.34,.13,w+.34),(188,177,156))

def midrise(width,depth,height,wall,trim,glass,shop,floors,balconies=True):
    b=B(); hw=width/2; hd=depth/2
    b.box((0,height/2,0),(width,height,depth),wall)
    base=4.0 if shop else 2.2
    b.box((0,.22,0),(width+.25,.44,depth+.25),(72,76,78))
    if shop:
        b.box((0,2.15,-hd-.09),(width-.8,3.45,.20),(22,31,39))
        bay=(width-2.0)/5
        for i in range(5):
            x=-width/2+1+bay*(i+.5)
            if i==2:
                b.box((x,2,-hd-.23),(1.25,3.0,.12),(35,55,67))
                b.box((x,2,-hd-.31),(.08,3.0,.08),(190,197,183))
            else:
                b.box((x,2.2,-hd-.23),(bay-.12,2.75,.12),(54,100,116))
                b.box((x,2.2,-hd-.31),(.07,2.75,.08),(204,191,162))
                b.box((x,2.2,-hd-.31),(bay-.12,.07,.08),(204,191,162))
        b.box((0,4.05,-hd-.24),(width-.6,.62,.44),(31,43,51))
        b.box((0,4.4,-hd-.64),(width-1.3,.13,.95),(187,56,44),rot=-.10)
        stripe=(width-1.3)/12
        for i in range(12):
            if i%2==0:
                x=-(width-1.3)/2+stripe*(i+.5); b.box((x,4.4,-hd-.65),(stripe*.8,.14,.96),(236,219,184),rot=-.10)
        b.box((0,4.95,-hd-.20),(width-2,.42,.17),(218,177,101))
    else: b.box((0,1.55,-hd-.08),(width-.9,2,.16),(37,60,70))
    fh=(height-base-1)/floors
    for f in range(floors):
        y=base+fh*(f+.5); b.box((0,base+fh*f,0),(width+.1,.16,depth+.1),trim)
        cols=max(4,int(width/5.2)); xs=np.linspace(-hw+1.5,hw-1.5,cols)
        for j,x in enumerate(xs):
            wh=min(1.8,fh*.56)
            win_front(b,x,y,-hd-.1,1.5,wh,trim,glass); win_front(b,x,y,hd+.1,1.5,wh,trim,glass)
            if balconies and f in (1,3) and j%3==1:
                b.box((x,y-fh*.33,-hd-.82),(2.15,.16,1.45),(173,165,147))
                b.box((x,y-fh*.02,-hd-1.48),(2.15,.08,.08),(34,43,47))
                for dx in [-1.03,1.03]: b.box((x+dx,y-fh*.18,-hd-1.48),(.08,.45,.08),(34,43,47))
                for dx in np.linspace(-.9,.9,6): b.box((x+dx,y-fh*.18,-hd-1.48),(.035,.38,.035),(34,43,47))
        zs=np.linspace(-hd+1.5,hd-1.5,max(3,int(depth/5.0)))
        for z in zs:
            win_side(b,-hw-.1,y,z,1.3,min(1.8,fh*.56),trim,glass)
            win_side(b, hw+.1,y,z,1.3,min(1.8,fh*.56),trim,glass)
    for x in [-hw+.35,hw-.35]:
        b.box((x,height/2,-hd-.15),(.38,height,.34),trim)
        b.box((x,height/2, hd+.15),(.38,height,.34),trim)
    b.box((0,height-.35,0),(width+.9,.58,depth+.9),trim)
    b.box((0,height+.22,0),(width+.4,.18,depth+.4),(48,52,59))
    for x,z in [(-hw*.55,-hd*.45),(hw*.52,hd*.42)]:
        b.box((x,height+.85,z),(2,1.1,1.7),(75,82,87))
        for xx in [-.6,-.2,.2,.6]: b.box((x+xx,height+.86,z-.88),(.07,.75,.07),(42,51,57))
    b.cyl((hw*.35,height+1.2,hd*.2),.65,1.7,(105,111,112),10)
    return b.finish()

assets={
"shop":midrise(24,20,36,(157,70,47),(218,199,166),(39,78,105),True,5,True),
"residential":midrise(18,16,23,(61,113,111),(209,197,171),(35,74,101),False,4,True),
"glass":midrise(26,22,52,(64,93,119),(173,191,202),(35,95,139),False,8,False)
}
b=B(); b.box((0,6,0),(30,12,24),(104,111,112))
for x in np.arange(-14.5,15,.65): b.box((x,6,-12.12),(.07,11.2,.18),(69,83,91))
b.box((0,3.4,-12.28),(8,6.6,.18),(31,38,43))
for y in np.arange(.6,6.4,.38): b.box((0,y,-12.40),(7.8,.055,.1),(183,192,190))
b.box((0,6.9,-12.4),(8.3,.42,.24),(222,166,55)); b.box((0,11.95,0),(30.5,.5,24.5),(62,69,73))
for x in [-10,10]: b.box((x,2.1,-12.25),(2.2,3.8,.25),(48,78,92))
for x in [-8,8]: b.box((x,12.8,0),(3.6,.9,3.0),(74,80,84))
assets["warehouse"]=b.finish()
b=B(); b.cyl((0,1.5,0),.28,3,(105,70,43),7)
for x,z,r,y,h,c in [(0,0,1.8,3.5,3.1,(42,116,58)),(-.8,.2,1.15,4.3,2.3,(57,137,64)),(.8,-.2,1.2,4.5,2.4,(49,125,58)),(0,.7,1,5.25,2.2,(76,151,72))]: b.cone((x,y,z),r,h,c,7)
assets["tree"]=b.finish()
b=B(); b.cyl((0,3.15,0),.12,6.3,(43,51,59),10); b.cyl((0,.18,0),.36,.36,(101,105,104),10)
b.box((.58,6.08,0),(1.25,.12,.12),(48,57,64)); b.box((1.12,5.87,0),(.7,.3,.48),(52,65,73)); b.box((1.12,5.68,0),(.53,.06,.36),(255,218,151)); assets["lamp"]=b.finish()
b=B(); b.box((0,.14,0),(.8,.28,.8),(70,73,72)); b.cyl((0,4.2,0),.13,8.1,(48,55,61),12); b.box((1.65,8.1,0),(3.3,.18,.18),(49,56,63)); b.box((3.1,7.38,0),(.92,2.5,.84),(28,34,39))
for y,c in [(8.12,(204,45,41)),(7.38,(227,164,48)),(6.64,(46,176,86))]:
    b.cyl((3.1,y,-.48),.25,.12,c,16,"z"); b.box((3.1,y+.19,-.54),(.65,.13,.18),(24,27,30))
assets["signal"]=b.finish()

def car(body=(190,55,43),taxi=False,van=False):
    b=B(); length=5 if van else 4.45; width=2.05 if van else 1.92
    b.box((0,.78,0),(width,.68,length),(27,31,35)); b.box((0,1,0),(width-.08,.72,length-.28),body)
    b.box((0,1.22,1.38),(width-.16,.32,1.25),body); b.box((0,1.27,-1.48),(width-.18,.38,.82),body)
    b.box((0,1.72,-.12),(width-.28,.88,2.05),body)
    b.box((0,1.94,.62),(1.48,.66,1.15),(28,56,75),rot=-.30); b.box((0,1.93,-.92),(1.46,.62,.92),(27,52,69),rot=.28)
    for x in [-.81,.81]:
        b.box((x,1.9,-.13),(.1,.78,1.9),(35,42,49)); b.box((x,1.88,.62),(.055,.57,.72),(40,79,101)); b.box((x,1.88,-.68),(.055,.55,.72),(40,79,101))
        b.box((x,1.46,0),(.18,.12,2.1),(32,38,44)); b.box((x*1.13,1.43,1.78),(.22,.18,.1),(239,224,177)); b.box((x*1.13,1.35,-2.08),(.22,.23,.1),(176,38,35))
        for z in [-1.35,1.35]:
            b.cyl((x,.55,z),.48,.28,(22,25,28),12,"x"); b.cyl((x*1.01,.55,z),.25,.30,(159,169,177),12,"x"); b.cyl((x*1.02,.55,z),.12,.32,(72,81,88),10,"x")
    b.box((0,.75,-2.25),(1.85,.25,.18),(38,43,47)); b.box((0,.75,2.25),(1.85,.22,.18),(38,43,47)); b.box((0,1,2.3),(.9,.28,.08),(29,34,37))
    if taxi:
        b.box((0,2.25,0),(.72,.2,.48),(235,190,44)); b.box((0,2.42,0),(.46,.12,.30),(245,218,100)); b.box((0,1.48,0),(1.96,.16,1.65),(225,184,43))
        for x in [-1.01,1.01]: b.box((x,1.43,0),(.07,.17,1.7),(35,38,40))
    return b.finish()
assets["car"]=car(); assets["taxi"]=car((226,181,48),True); assets["van"]=car((196,201,198),van=True)

lines=['// Generated flat-shaded low-poly city meshes. Do not edit by hand.','struct CityMeshV { float x,y,z,r,g,b; };']
for name,mesh in assets.items():
    verts=np.asarray(mesh.vertices); faces=np.asarray(mesh.faces); colors=np.asarray(mesh.visual.face_colors); rows=[]
    for fi,face in enumerate(faces):
        rgb=np.clip(colors[fi,:3].astype(float)/255.0,0,1)
        for vi in face: rows.append((*verts[vi],*rgb))
    lines.append(f"static const CityMeshV CITY_{name.upper()}[] = {{")
    lines.extend("{"+",".join(f"{v:.5f}f" for v in row)+"}," for row in rows)
    lines.append("};"); lines.append(f"static constexpr int CITY_{name.upper()}_N = {len(rows)};")
    print(name,"triangles",len(faces))
OUT.write_text(chr(10).join(lines) + chr(10), encoding="utf-8")
print("Wrote",OUT,OUT.stat().st_size,"bytes")
