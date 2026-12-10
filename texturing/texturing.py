import math
import os
from typing import List, Tuple, Optional

import numpy as np
import open3d as o3d

from config import TEXTURES_FOLDER
from dto.enum.construction_type import ConstructionType
from dto.input_params.gen_model_type import Type
from dto.mesh import ConstructionMesh
from generator import generator
from texturing import GENERATED_SOURCES_DIR

WALL_TEXTURE_WORLD_SIZE = 300.0


def project_point_to_uv(point: np.ndarray, projection_axis: int) -> Tuple[float, float]:
    if projection_axis == 0:
        u, v = point[1], point[2]
    elif projection_axis == 1:
        u, v = point[0], point[2]
    else:
        u, v = point[0], point[1]
    return u, v


def calculate_world_mesh_uvs(vertices: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    uvs = []
    for triangle in triangles:
        a, b, c = vertices[triangle[0]], vertices[triangle[1]], vertices[triangle[2]]
        normal = np.cross(b - a, c - a)
        projection_axis = int(np.argmax(np.abs(normal)))
        uvs.extend(project_point_to_uv(point, projection_axis) for point in (a, b, c))
    return np.asarray(uvs, dtype=float)


def calculate_mesh_uvs(vertices: np.ndarray, triangles: np.ndarray) -> List[Tuple[float, float]]:
    return [tuple(uv) for uv in calculate_world_mesh_uvs(vertices, triangles) / WALL_TEXTURE_WORLD_SIZE]


_texture_image = None
_texture_image_path = None


def tile_wall_texture(tiles_u: int, tiles_v: int, texture_path: str) -> o3d.geometry.Image:
    global _texture_image, _texture_image_path
    if _texture_image_path != texture_path:
        _texture_image = np.asarray(o3d.io.read_image(os.path.join(TEXTURES_FOLDER, texture_path)))
        _texture_image_path = texture_path
    repeats = (tiles_v, tiles_u) + (1,) * (_texture_image.ndim - 2)
    return o3d.geometry.Image(np.ascontiguousarray(np.tile(_texture_image, repeats)))


def read_texture_image(texture_path: str) -> o3d.geometry.Image:
    return o3d.io.read_image(os.path.join(TEXTURES_FOLDER, texture_path))


def calculate_tiles(uvs: np.ndarray) -> Tuple[float, float, int, int]:
    u_min, v_min = uvs.min(axis=0)
    u_max, v_max = uvs.max(axis=0)
    u_origin = math.floor(u_min / WALL_TEXTURE_WORLD_SIZE) * WALL_TEXTURE_WORLD_SIZE
    v_origin = math.floor(v_min / WALL_TEXTURE_WORLD_SIZE) * WALL_TEXTURE_WORLD_SIZE
    tiles_u = max(1, math.ceil((u_max - u_origin) / WALL_TEXTURE_WORLD_SIZE - 1e-9))
    tiles_v = max(1, math.ceil((v_max - v_origin) / WALL_TEXTURE_WORLD_SIZE - 1e-9))
    return u_origin, v_origin, tiles_u, tiles_v


def fill_by_texture(mesh: ConstructionMesh, texture_path: str):
    vertices = np.asarray(mesh.mesh.vertices)
    triangles = np.asarray(mesh.mesh.triangles)
    if len(triangles) == 0:
        return
    world_uvs = calculate_world_mesh_uvs(vertices, triangles)
    u_origin, v_origin, tiles_u, tiles_v = calculate_tiles(world_uvs)
    uvs = (world_uvs - np.array([u_origin, v_origin])) / np.array(
        [tiles_u * WALL_TEXTURE_WORLD_SIZE, tiles_v * WALL_TEXTURE_WORLD_SIZE]
    )
    mesh.mesh.triangle_uvs = o3d.utility.Vector2dVector(uvs)
    mesh.mesh.triangle_material_ids = o3d.utility.IntVector([0] * len(triangles))
    mesh.mesh.textures = [tile_wall_texture(tiles_u, tiles_v, texture_path)]


def calculate_mesh_projection_axis(vertices: np.ndarray, triangles: np.ndarray) -> int:
    weights = np.zeros(3)
    for triangle in triangles:
        a, b, c = vertices[triangle[0]], vertices[triangle[1]], vertices[triangle[2]]
        weights += np.abs(np.cross(b - a, c - a))
    return int(np.argmax(weights))


def stretch_by_texture(mesh: ConstructionMesh, texture_path: str):
    vertices = np.asarray(mesh.mesh.vertices)
    triangles = np.asarray(mesh.mesh.triangles)
    if len(triangles) == 0:
        return
    projection_axis = calculate_mesh_projection_axis(vertices, triangles)
    vertex_uvs = np.asarray([project_point_to_uv(vertex, projection_axis) for vertex in vertices])
    world_uvs = vertex_uvs[triangles.reshape(-1)]
    u_min, v_min = world_uvs.min(axis=0)
    u_max, v_max = world_uvs.max(axis=0)
    uvs = (world_uvs - np.array([u_min, v_min])) / np.array(
        [max(u_max - u_min, 1e-9), max(v_max - v_min, 1e-9)]
    )
    uvs[:, 1] = 1.0 - uvs[:, 1]
    mesh.mesh.triangle_uvs = o3d.utility.Vector2dVector(uvs)
    mesh.mesh.triangle_material_ids = o3d.utility.IntVector([0] * len(triangles))
    mesh.mesh.textures = [read_texture_image(texture_path)]


def get_fallback_texture_path(constr_type: ConstructionType) -> Optional[str]:
    if constr_type == ConstructionType.WALL \
            or constr_type == ConstructionType.FLOOR \
            or constr_type == ConstructionType.CEILING:
        return "brick2.png"
    elif constr_type == ConstructionType.ROOF:
        return "roof_tiles1.png"
    elif constr_type == ConstructionType.DOOR:
        return "door2.png"
    elif constr_type == ConstructionType.BEAM:
        return "wood1.png"
    elif constr_type == ConstructionType.WINDOW:
        return "glass1.png"
    return None


def get_texture_path(
        constr_type: ConstructionType,
        texture_description: Optional[str] = None,
        is_vector: bool = False
) -> Optional[str]:
    output_path = os.path.join(GENERATED_SOURCES_DIR, f"texture_{constr_type.value}.png")
    if os.path.exists(output_path):
        return output_path
    if texture_description is not None:
        generator.main(
            prompt=texture_description,
            model_type=Type.FALLBACK,
            output_path=output_path,
            fallback_image=get_fallback_texture_path(constr_type=constr_type)
        )
        # if is_vector:
        # vectorize texture
        return output_path
    else:
        return get_fallback_texture_path(constr_type)


def prepare_folder():
    if not os.path.exists(GENERATED_SOURCES_DIR):
        os.mkdir(GENERATED_SOURCES_DIR)
    else:
        for file_path in os.listdir(GENERATED_SOURCES_DIR):
            os.remove(os.path.join(GENERATED_SOURCES_DIR, file_path))


def apply_textures(meshes: List[ConstructionMesh]):
    prepare_folder()
    for mesh in meshes:
        texture_path = get_texture_path(constr_type=mesh.construction_type)
        if texture_path is None:
            continue
        if mesh.construction_type == ConstructionType.WALL \
                or mesh.construction_type == ConstructionType.FLOOR \
                or mesh.construction_type == ConstructionType.CEILING \
                or mesh.construction_type == ConstructionType.ROOF \
                or mesh.construction_type == ConstructionType.BEAM:
            fill_by_texture(mesh, texture_path)
        elif mesh.construction_type == ConstructionType.DOOR \
                or mesh.construction_type == ConstructionType.WINDOW:
            stretch_by_texture(mesh, texture_path)
