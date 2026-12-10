// SPDX-License-Identifier: MIT
import { app, conf, modules, E } from "./Styx3D.js";
import { MapControls } from "three/addons/controls/MapControls.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { ViewHelper } from "three/addons/helpers/ViewHelper.js";
import { OutlineEffect } from "three/addons/effects/OutlineEffect.js";
import * as BufferGeometryUtils from "three/addons/utils/BufferGeometryUtils.js";
import * as meshline from "lib/meshline/meshline.js";
import * as tiles from "lib/3d-tiles-renderer/3d-tiles-renderer.js";
import { setupExports } from "./exports.js";

Object.assign(globalThis, { app, conf });
Object.assign(modules, { MapControls, OrbitControls, ViewHelper, BufferGeometryUtils, meshline, "3d-tiles-renderer": tiles });

window.addEventListener("DOMContentLoaded", async () => {
    try {
        const response = await fetch("./data/config.json");
        if (!response.ok) throw new Error("Could not load viewer settings.");
        const config = await response.json();
        for (const [key, value] of Object.entries(config.conf)) {
            if (key === "outline") continue;
            if (value && typeof value === "object") Object.assign(conf[key], value);
            else conf[key] = value;
        }
        if (config.conf.outline) modules.OutlineEffect = OutlineEffect;
        if (config.controls === "Orbit") delete modules.MapControls;
        if (config.conf.coord.latlon) {
            await new Promise<void>((resolve, reject) => {
                const script = document.createElement("script");
                script.src = "./js/lib/proj4js/proj4.js";
                script.onload = () => resolve();
                script.onerror = () => reject(new Error("Could not load coordinate projection library."));
                document.head.appendChild(script);
            });
        }
        app.init(E("view"));
        E("header").innerHTML = config.header;
        E("footer").innerHTML = config.footer;
        setupExports();
        await app.loadJSONFile("./data/scene.json");
        app.start();
        app.render();
    } catch (error) {
        E("msgbar").style.display = "block";
        E("msgcontent").textContent = "Could not load exported scene: " + error.message;
        throw error;
    }
});
