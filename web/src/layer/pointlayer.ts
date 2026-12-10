// (C) 2014 Minoru Akagi
// SPDX-License-Identifier: MIT

import { THREE } from "../three.js";

import { deg2rad, LayerType, UV } from "../core.js";
import { BuilderBase, VectorLayer } from "./vectorlayer.js";

import type { GeomData, Vec3, FeatureBlockData, FeatureData, PointLayerProperties, VectorLayerData } from "../types.js";
import type { Scene } from "../scene.js";


const HALF_PI = Math.PI / 2;


export class PointLayer extends VectorLayer {

    BuilderFactory = {
        "Sphere": SphereBuilder,
        "Cylinder": CylinderBuilder,
        "Cone": ConeBuilder,
        "Box": BoxBuilder,
        "Disk": DiskBuilder,
        "Plane": PlaneBuilder,
        "Point": PointBuilder,
        "Billboard": BillboardBuilder,
    }

    declare properties: PointLayerProperties;

    constructor() {
        super();
        this.type = LayerType.Point;
    }

    buildLabels(features) {
        super.buildLabels(features, f => f.geom.pts);
    }

}


class Builder extends BuilderBase {

    geometry = null;

    createObjects(f: FeatureData) {
        const { geometry, layer } = this;
        const material = layer.materials.mtl(f.mtl.idx);
        const geom = f.geom as GeomData;

        const meshes = [];
        for (const pt of geom.pts as Vec3[]) {
            const mesh = new THREE.Mesh(geometry, material);
            this.transform(mesh, geom, pt);

            meshes.push(mesh);
        }
        return meshes;
    }

    transform(mesh: THREE.Mesh, geom: GeomData, pt: Vec3) { }

}


class SphereBuilder extends Builder {

    type = "Sphere";

    constructor(layer) {
        super(layer);

        this.geometry = new THREE.SphereGeometry(1, 32, 32);
    }

    transform(mesh: THREE.Mesh, geom: GeomData, pt: Vec3) {
        mesh.scale.setScalar(geom.r);
        mesh.position.fromArray(pt);
    }

}


class BoxBuilder extends Builder {

    type = "Box";

    constructor(layer) {
        super(layer);

        this.geometry = new THREE.BoxGeometry(1, 1, 1);
    }

    transform(mesh: THREE.Mesh, geom: GeomData, pt: Vec3) {
        mesh.scale.set(geom.w, geom.h, geom.d);
        mesh.rotation.x = HALF_PI;
        mesh.position.set(pt[0], pt[1], pt[2] + geom.h / 2);
    }

}


class DiskBuilder extends Builder {

    type = "Disk";

    constructor(layer) {
        super(layer);

        this.geometry = new THREE.CircleGeometry(1, 32);
    }

    transform(mesh: THREE.Mesh, geom: GeomData, pt: Vec3) {
        mesh.scale.set(geom.r, geom.r * this.zScale, 1);
        mesh.rotateOnWorldAxis(UV.i, -geom.d * deg2rad);
        mesh.rotateOnWorldAxis(UV.k, -geom.dd * deg2rad);
        mesh.position.fromArray(pt);
    }

}


class PlaneBuilder extends Builder {

    type = "Plane";

    constructor(layer) {
        super(layer);

        this.geometry = new THREE.PlaneGeometry(1, 1, 1, 1);
    }

    transform(mesh: THREE.Mesh, geom: GeomData, pt: Vec3) {
        mesh.scale.set(geom.w, geom.l * this.zScale, 1);
        mesh.rotateOnWorldAxis(UV.i, -geom.d * deg2rad);
        mesh.rotateOnWorldAxis(UV.k, -geom.dd * deg2rad);
        mesh.position.fromArray(pt);
    }

}


class CBuilderBase extends Builder {

    transform(mesh: THREE.Mesh, geom: GeomData, pt: Vec3) {
        mesh.scale.set(geom.r, geom.h, geom.r);
        mesh.rotation.x = HALF_PI;
        mesh.position.set(pt[0], pt[1], pt[2] + geom.h / 2);
    }

}


class CylinderBuilder extends CBuilderBase {

    type = "Cylinder";

    constructor(layer) {
        super(layer);

        this.geometry = new THREE.CylinderGeometry(1, 1, 1, 32);
    }

}


class ConeBuilder extends CBuilderBase {

    type = "Cone";

    constructor(layer) {
        super(layer);

        this.geometry = new THREE.CylinderGeometry(0, 1, 1, 32);
    }

}


class PointBuilder extends Builder {

    type = "Point";

    build(features: FeatureData[], startIndex: number) {
        const { layer } = this;
        for (let fidx = 0; fidx < features.length; fidx++) {
            const f = features[fidx];
            const { pts } = f.geom as GeomData;

            const obj = new THREE.Points(
                new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(pts as number[], 3)),
                layer.materials.mtl(f.mtl.idx)
            );
            obj.userData.properties = f.prop;

            layer.addFeature(startIndex + fidx, f, [obj]);
        }
    }

}


class BillboardBuilder extends Builder {

    type = "Billboard";

    build(features: FeatureData[], startIndex: number) {
        const { layer } = this;
        const { materials } = layer;

        const errMtl = {
            mtl: new THREE.SpriteMaterial({ color: 0xffffff }),
            callbackOnLoad: () => { }
        };

        features.forEach((f, fidx) => {
            const material = (f.mtl) ? materials.array[f.mtl.idx] : errMtl;
            const mtl = material.mtl as THREE.SpriteMaterial;

            if (!f.mtl) {
                console.warn("[" + layer.properties.name + "] Billboard: There is a missing material.");
            }

            const { size, pts } = f.geom as GeomData;
            const sprites = [];
            for (const pt of pts as Vec3[]) {
                const sprite = new THREE.Sprite(mtl);

                sprite.position.fromArray(pt);
                sprite.scale.set(size, size, 1);
                sprite.userData.properties = f.prop;

                sprites.push(sprite);
            }

            material.callbackOnLoad(() => {
                const image = mtl.map.image as HTMLImageElement;
                const scaleY = size * image.height / image.width;

                for (const sprite of sprites) {
                    sprite.scale.set(size, scaleY, 1);
                    sprite.updateMatrixWorld();
                }
            });

            layer.addFeature(startIndex + fidx, f, sprites);
        });
    }

}
