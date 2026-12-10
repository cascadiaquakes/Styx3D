// Cross-section texture mapping from the auto_uv_wrap branch.
// SPDX-License-Identifier: MIT
import { THREE } from "./three.js";

/** Map section distance to U and elevation to V. Duplicate tessellation vertices
 * receive identical UVs. Using the wider horizontal axis also supports N–S sections.
 * Non-planar sections are projected; they are not unwrapped along a curved path.
 */
export function setBufferGeometryAutoUV(geom: THREE.BufferGeometry, reverseUV = false) {
    const positions = geom.getAttribute("position");
    if (!positions || !positions.count) return;
    geom.computeBoundingBox();
    const { min, max } = geom.boundingBox;
    const dx = max.x - min.x, dy = max.y - min.y, dz = max.z - min.z;
    const useX = dx >= dy;
    const uvs = new Float32Array(positions.count * 2);
    for (let i = 0; i < positions.count; i++) {
        let u: number, v: number;
        if (dz > 0) {
            u = useX ? (positions.getX(i) - min.x) / (dx || 1)
                     : (positions.getY(i) - min.y) / (dy || 1);
            v = (positions.getZ(i) - min.z) / dz;
        } else {
            // Preserve the original branch's plan-view orientation for flat polygons.
            u = 1 - (positions.getY(i) - min.y) / (dy || 1);
            v = (positions.getX(i) - min.x) / (dx || 1);
        }
        uvs[i * 2] = reverseUV ? 1 - u : u;
        uvs[i * 2 + 1] = v;
    }
    geom.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
}
