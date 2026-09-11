import math
from typing import List, Tuple

import numpy as np
import open3d as o3d

from config import WALL_TEXTURE_PATH
from dto.mesh import ConstructionMesh

WALL_TEXTURE_WORLD_SIZE = 500.0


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


def tile_wall_texture(tiles_u: int, tiles_v: int) -> o3d.geometry.Image:
    global _texture_image
    if _texture_image is None:
        _texture_image = np.asarray(o3d.io.read_image(WALL_TEXTURE_PATH))
    repeats = (tiles_v, tiles_u) + (1,) * (_texture_image.ndim - 2)
    return o3d.geometry.Image(np.ascontiguousarray(np.tile(_texture_image, repeats)))


def calculate_tiles(uvs: np.ndarray) -> Tuple[float, float, int, int]:
    u_min, v_min = uvs.min(axis=0)
    u_max, v_max = uvs.max(axis=0)
    u_origin = math.floor(u_min / WALL_TEXTURE_WORLD_SIZE) * WALL_TEXTURE_WORLD_SIZE
    v_origin = math.floor(v_min / WALL_TEXTURE_WORLD_SIZE) * WALL_TEXTURE_WORLD_SIZE
    tiles_u = max(1, math.ceil((u_max - u_origin) / WALL_TEXTURE_WORLD_SIZE - 1e-9))
    tiles_v = max(1, math.ceil((v_max - v_origin) / WALL_TEXTURE_WORLD_SIZE - 1e-9))
    return u_origin, v_origin, tiles_u, tiles_v


def apply_wall_texture(mesh: ConstructionMesh):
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
    mesh.mesh.textures = [tile_wall_texture(tiles_u, tiles_v)]
