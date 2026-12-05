#!/usr/bin/env python3
"""Bake the CC0 Low Poly City Kit GLBs into small flat-colour GLES vertex arrays."""
from pathlib import Path
import sys
import numpy as np
import trimesh

if len(sys.argv) != 2:
    raise SystemExit("usage: import_city_kit.py /path/to/kit-cidade-lowpoly")
PACK = Path(sys.argv[1])
OUT = Path("NeonRush/app/src/main/cpp/city_models_generated.h")
LICENSE = PACK / "LICENSE"
if not (PACK / "models/catalogo.json").is_file() or not LICENSE.is_file():
    raise SystemExit("The city kit checkout is incomplete")

# Target dimensions are base model dimensions expected by the current city layout.
# Road tiles stay at the kit's exact 2 x 2 metre size and are instanced at 15x.
SPECS = {
    "SHOP": ("comercial/loja_esquina.glb", (12.0, 9.0, 12.0), False),
    "OFFICE": ("comercial/escritorio.glb", (18.0, 24.0, 18.0), False),
    "HOTEL": ("comercial/hotel.glb", (18.0, 24.0, 18.0), False),
    "RESIDENTIAL": ("residencial/predio_alto.glb", (18.0, 23.0, 16.0), False),
    "HOUSE": ("residencial/casa_sobrado.glb", (12.0, 9.0, 12.0), False),
    "WAREHOUSE": ("industrial/galpao.glb", (30.0, 12.0, 24.0), False),
    "TREE": ("vegetacao/ipe_amarelo.glb", (4.0, 7.0, 4.0), False),
    "TREE_ALT": ("vegetacao/araucaria.glb", (4.0, 9.0, 4.0), False),
    "LAMP": ("mobiliario/poste_luz.glb", (3.3, 6.3, 1.5), False),
    "SIGNAL": ("mobiliario/semaforo.glb", (5.0, 8.0, 2.4), False),
    # The gameplay vehicle's canonical forward axis is +Z; the kit cars face -Z.
    "CAR": ("veiculos/carro.glb", (2.05, 2.4, 4.45), True),
    "TAXI": ("veiculos/taxi.glb", (2.05, 2.4, 4.45), True),
    "BUS": ("veiculos/onibus.glb", (2.6, 3.4, 8.5), True),
    "PARK": ("parques/parque.glb", (90.0, 4.0, 90.0), False),
    "BUS_STOP": ("mobiliario/ponto_onibus.glb", (6.0, 3.5, 5.0), False),
    "HOSPITAL": ("publicos/hospital.glb", (36.0, 18.0, 36.0), False),
    "ROAD_STRAIGHT": ("ruas/asfalto_reta.glb", None, False),
    "ROAD_CROSS": ("ruas/asfalto_cruzamento.glb", None, False),
    "ROAD_CROSSWALK": ("ruas/asfalto_faixa_pedestre.glb", None, False),
}

def load_meshes(path: Path):
    scene = trimesh.load(path, force="scene", process=False)
    if isinstance(scene, trimesh.Trimesh):
        return [scene]
    result = []
    for node in scene.graph.nodes_geometry:
        transform, geom_name = scene.graph.get(node)
        mesh = scene.geometry[geom_name].copy()
        mesh.apply_transform(transform)
        if len(mesh.faces):
            result.append(mesh)
    if not result:
        raise RuntimeError(f"No triangle meshes in {path}")
    return result

def get_face_colours(mesh):
    count = len(mesh.faces)
    visual = mesh.visual
    # The pack uses one flat PBR colour per material/mesh. GLB import usually
    # exposes this as face colours; material fallback handles importer variants.
    try:
        colours = np.asarray(visual.face_colors)
        if colours.ndim == 2 and len(colours) == count:
            return colours[:, :3].astype(np.float32) / 255.0
    except Exception:
        pass
    material = getattr(visual, "material", None)
    factor = getattr(material, "baseColorFactor", None) if material is not None else None
    if factor is not None:
        rgb = np.asarray(factor[:3], dtype=np.float32)
        if rgb.max() > 1.0:
            rgb /= 255.0
        return np.tile(np.clip(rgb, 0.0, 1.0), (count, 1))
    try:
        colours = np.asarray(visual.vertex_colors)
        if colours.ndim == 2 and len(colours) == len(mesh.vertices):
            return colours[mesh.faces, :3].mean(axis=1).astype(np.float32) / 255.0
    except Exception:
        pass
    return np.tile(np.array([0.55, 0.58, 0.60], dtype=np.float32), (count, 1))

def bake_asset(name, relative_path, target_size, rotate_car):
    path = PACK / "models" / relative_path
    if not path.is_file():
        raise SystemExit(f"Missing CC0 model: {path}")
    meshes = load_meshes(path)
    # Merge only after applying glTF node transforms, retaining material colours.
    mesh = trimesh.util.concatenate(meshes)
    if rotate_car:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 1, 0]))
    if target_size is not None:
        bounds = mesh.bounds
        extent = bounds[1] - bounds[0]
        if np.any(extent < 1.0e-5):
            raise SystemExit(f"Degenerate bounds for {relative_path}: {extent}")
        vertices = np.asarray(mesh.vertices, dtype=np.float64).copy()
        vertices[:, 0] = (vertices[:, 0] - (bounds[0, 0] + bounds[1, 0]) * 0.5) * target_size[0] / extent[0]
        vertices[:, 1] = (vertices[:, 1] - bounds[0, 1]) * target_size[1] / extent[1]
        vertices[:, 2] = (vertices[:, 2] - (bounds[0, 2] + bounds[1, 2]) * 0.5) * target_size[2] / extent[2]
        mesh.vertices = vertices
    faces = np.asarray(mesh.faces, dtype=np.int64)
    colours = get_face_colours(mesh)
    vertices = np.asarray(mesh.vertices, dtype=np.float64)
    rows = []
    for index, face in enumerate(faces):
        rgb = np.clip(colours[index], 0.0, 1.0)
        for vertex_index in face:
            x, y, z = vertices[vertex_index]
            rows.append((x, y, z, rgb[0], rgb[1], rgb[2]))
    print(f"{name}: {len(faces)} tris from {relative_path}")
    return rows

lines = [
    "// Generated from kayquer/kit-cidade-lowpoly (CC0 1.0). Do not edit by hand.",
    "struct CityMeshV { float x,y,z,r,g,b; };",
]
for name, (relative_path, target_size, rotate_car) in SPECS.items():
    rows = bake_asset(name, relative_path, target_size, rotate_car)
    lines.append(f"static const CityMeshV CITY_{name}[] = {{")
    lines.extend("{" + ",".join(f"{float(v):.5f}f" for v in row) + "}," for row in rows)
    lines.append("};")
    lines.append(f"static constexpr int CITY_{name}_N = {len(rows)};")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

notice = Path("NeonRush/ASSETS_LICENSES.md")
notice.write_text(
    "# Third-party assets\n\n"
    "City buildings, vehicles, vegetation, street furniture, and road tiles are based on "
    "[Low Poly City Kit](https://github.com/kayquer/kit-cidade-lowpoly) by kkyqr.\n\n"
    "The kit is released under **CC0 1.0 Universal**. Models are converted from GLB into "
    "flat-colour vertex arrays for the Android renderer. Attribution is optional.\n",
    encoding="utf-8",
)
print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")
