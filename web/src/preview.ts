// (C) 2017 Minoru Akagi
// SPDX-License-Identifier: MIT

import { app, conf, debugLog, gui, modules, E } from "./Styx3D.js";
import { setupExports, exportScene } from "./exports.js";
export { exportScene };
const THREE = modules.THREE;
export { app, conf, gui, modules, THREE }

import { ViewHelper } from "three/addons/helpers/ViewHelper.js";
modules.ViewHelper = ViewHelper;

import type { Mesh, MeshLambertMaterial } from "three";
import type { CameraState, PreviewData, SceneProperties } from "./types.js";
import type { DEMLayer } from "./layer/demlayer.js";

conf.preview = {

	showFPS: false,

	showCameraInfo: true

};

/* Used for FPS display */
let tickCount = 0;
let lastFPS = 0;
let lastFPSTime = 0;


export const preview = {

	renderEnabled: true,

	/**
	 * Whether to suppress rendering while data is loading.
	 */
	noRenderDuringLoad: true,

	/**
	 * Indicates whether scene/layer/block data sent from Python (such as scene/layer properties,
	 * DEM grids, feature geometries, and images) is being loaded; if block data includes image data,
	 * it remains true until the images have been loaded as textures.
	 */
	isDataLoading: false
};

/**
 * Initialize the viewer
 */
export function init(off_screen: boolean, debug_mode: number, qgis_version: number, modules_to_load: string[]) {

	conf.debugMode = debug_mode;
	conf.qgisVersion = qgis_version;

	const setup = () => {
		pyObj.sendData.connect((data, viaQueue) => {
			const result = loadData(data, viaQueue);

			if (conf.debugMode) {
				const dataType = data.type || "unknown";
				console.debug("↓" + dataType + " data " + (result ? "loaded" : "loading error"), data);
			}
		});

		loadModules(modules_to_load).then(() => _init(off_screen));
	};

	setup();
}

function _init(off_screen) {

	const container = E("view");
	try {
		app.init(container);
		setupExports();
	} catch (error) {
		showMessageBar("Could not start the 3D viewer. Check that WebGL2 is enabled in your browser, then reload this page.", "error");
		throw error;
	}

	if (off_screen) {
		E("progress").style.display = "none";
		const renderOffscreen = app.render;
		app.render = () => { };		// No need to render the scene before it has fully loaded.
		app.addEventListener("sceneLoaded", () => {
			app.scene.sphereNeedsUpdate = true;

			app.render = renderOffscreen;
			app.render(true);
		});
	}
	else {
		E("closemsgbar").onclick = closeMessageBar;

		if (app.controls) {
			const helpUrl = "./help/" + app.controls.constructor.name + ".html";
			fetch(helpUrl).then(async (response) => {
				if (response.ok) E("usage").innerHTML = await response.text();
			});
		}
	}

	app.addEventListener("loadComplete", () => {
		preview.isDataLoading = false;
		pyObj.emitDataLoaded();

		app.render();
	});

	app.addEventListener("loadError", () => {
		pyObj.emitDataLoadError();
	});

	app.addEventListener("sceneLoaded", () => {
		pyObj.emitSceneLoaded();
	});

	if (conf.preview.showFPS) {
		showFPS();
	}

	pyObj.emitInitialized();
}

//// load functions
function loadModules(module_paths: string[]): Promise<void> {
	return module_paths.reduce((promise, path) => {
		return promise.then(() => new Promise<void>((resolve) => {
			loadScriptFile(path, resolve, true);
		}));
	}, Promise.resolve());
}

/**
 * Loads JSON-compatible data or handles signals, commands and requests
 * @returns true if no error occurs.
 */
function loadData(data: PreviewData, viaQueue: boolean): boolean {
	debugLog("Loading data.", data.type || "unknown");

	if (viaQueue) {
		preview.isDataLoading = true;
		app.loadingManager.itemStart("data");
	}

	let result = true;
	switch (data.type) {
		case "scene":
			if (data.properties !== undefined) {
				_requestCameraUpdate(data.properties);
			}
		// fall through
		case "layer":
		case "block":
		case "tile":
			result = app.loadData(data);

			if ("progress" in data) {
				debugLog("Progress:", data.progress);
				updateProgressBar(data.progress);
			}
			break;

		case "signal":
			if (data.name === "queueCompleted") {
				tasksAndLoadingFinalized(data.success, data.is_scene);

				// Temporary workaround: schedule a delayed redraw to ensure changes
				// to the scene are rendered even on low-performance systems.
				setTimeout(() => app.render(), 300);
			}
			else if (data.name === "demMtlChanged") {
				const layer = app.scene.mapLayers[data.layer] as DEMLayer;
				if (layer) layer.currentMtlIndex = data.mtlIndex;
			}
			break;

		case "labels":
			E("header").innerHTML = data.Header || "";
			E("footer").innerHTML = data.Footer || "";
			break;

		case "cameraState":
			setCameraState(data.state);
			break;
	}

	if (viaQueue) {
		app.loadingManager.itemEnd("data");
	}

	return result;
}

function _requestCameraUpdate(sp: SceneProperties) {
	// update camera position - keep relative position to base extent
	const lastP = app.scene.userData;
	const lastBE = lastP.baseExtent;
	if (lastBE === undefined) return;

	const be = sp.baseExtent;
	const v0 = new THREE.Vector3(lastBE.cx, lastBE.cy, 0).sub(lastP.origin);
	const v1 = new THREE.Vector3(be.cx, be.cy, 0).sub(sp.origin);
	const s = be.width / lastBE.width;

	const pos = new THREE.Vector3().copy(app.camera.position).sub(v0).multiplyScalar(s).add(v1);
	const focal = new THREE.Vector3().copy(app.controls.target).sub(v0).multiplyScalar(s).add(v1);

	let near, far;
	if (s != 1) {
		near = 0.001 * be.width;
		far = 100 * be.width;
	}
	app.scene.requestCameraUpdate(pos, focal, near, far);
}

export function loadScriptFile(path: string, callback?: () => void, isModule = false, isNamespace = false) {
	if (isModule) {
		const mod = path.split("/").pop().split(".")[0];
		import(path).then(module => {
			if (isNamespace) {
				modules[mod] = module;
			} else {
				modules[mod] = module[mod];
			}
			if (callback) callback();
		});
		return;
	}

	if (path.startsWith("lib/")) path = "./js/" + path;
	const url = new URL(path, document.baseURI).toString();

	for (const elm of document.head.getElementsByTagName("script")) {
		if (elm.src == url) {
			if (callback) callback();
			return false;
		}
	}

	const s = document.createElement("script");
	s.src = url;
	if (callback) s.onload = callback;
	document.head.appendChild(s);
	return true;
}

export function hideLayer(layerId: number, remove_obj: boolean = false) {
	const layer = app.scene.mapLayers[layerId];
	if (layer === undefined) return;

	layer.visible = false;
	if (remove_obj) layer.clearObjects();
	updateEmptyState();
}

function updateEmptyState() {
	E("viewer-empty").hidden = Object.values(app.scene.mapLayers).some(layer =>
		layer.visible && layer.objectGroup.children.length > 0);
}

let progressFadeoutSet = false;
function tasksAndLoadingFinalized(success: boolean, is_scene: boolean) {
	updateEmptyState();
	// hide progress bar
	E("progressbar").classList.add("fadeout");
	progressFadeoutSet = true;

	if (success && is_scene) {
		setTimeout(function () {
			app.dispatchEvent({ type: "sceneLoaded" });
		}, 0);
	}
	else {
		app.scene.sphereNeedsUpdate = true;
	}
}

function updateProgressBar(loaded: number, total: number = 100) {
	E("progressbar").style.width = (loaded / total * 100) + "%";
	if (progressFadeoutSet) {
		E("progressbar").classList.remove("fadeout");
		progressFadeoutSet = false;
	}
}

function showFPS() {
	lastFPSTime = Date.now();

	window.setInterval(function () {
		const now = Date.now();
		const elapsed = now - lastFPSTime;
		const fps = Math.round(tickCount / elapsed * 1000);

		if (fps != lastFPS) {
			E("fps").innerText = "[FPS] " + fps;
			lastFPS = fps;
		}

		lastFPSTime = now;
		tickCount = 0;
	}, 1000);
}

export function requestRendering() {
	requestAnimationFrame(function () {
		app.render(true);
		pyObj.emitRequestedRenderingFinished();
	});
}

let barTimerId: number | null = null;
export function showMessageBar(message: string, className = "warning", timeout_ms: number = 0) {
	if (barTimerId !== null) {
		clearTimeout(barTimerId);
		barTimerId = null;
	}
	if (timeout_ms) {
		barTimerId = setTimeout(closeMessageBar, timeout_ms);
	}

	E("msgcontent").innerHTML = message;

	const e = E("msgbar");
	e.style.display = "block";
	e.classList.remove(...e.classList);
	e.classList.add(className);
}

export function closeMessageBar() {
	E("msgbar").style.display = "none";
	barTimerId = null;
}

function showStatusMessage(message: string, timeout_ms: number = 0) {
	pyObj.showStatusMessage(message, timeout_ms);
	console.info(message);
}

function clearStatusMessage() {
	showStatusMessage("");
}

export function setOutlineEffectEnabled(enabled: boolean) {
	if (enabled) {
		import("three/addons/effects/OutlineEffect.js").then(({ OutlineEffect }) => {
			app.effect = new OutlineEffect(app.renderer);
		});
	}
	else {
		app.effect = undefined;
	}
}

export function setBackgroundColor(color: number, alpha: number) {
	app.renderer.setClearColor(color, alpha);
	app.render();
}

//// camera
export function switchCamera(is_ortho: boolean) {
	app.buildCamera(is_ortho);
	app.controls.object = app.camera;
	app.controls.reset();

	console.log("Camera switched to " + ((is_ortho) ? "orthographic" : "perspective") + " camera.");

	// change parent of light
	const p = app.scene.userData;
	if (p.light) {
		app.scene.dispatchEvent({ type: "lightChanged", light: p.light });
	}

	// rebuild view helper
	if (app.viewHelper) {
		app.viewHelper.dispose();
		app.buildViewHelper();
	}

	app.updateControlsAndRender();
}

/**
 * Get current camera position and its target.
 */
export function cameraState(flat: boolean | number) {
	const p = app.scene.toMapCoordinates(app.camera.position),
		t = app.scene.toMapCoordinates(app.controls.target);
	if (flat) {
		return {
			x: p.x, y: p.y, z: p.z, fx: t.x, fy: t.y, fz: t.z
		};
	}

	return {
		pos: { x: p.x, y: p.y, z: p.z },
		lookAt: { x: t.x, y: t.y, z: t.z }
	};
}

function setCameraState(s: CameraState) {
	if ("pos" in s) {
		app.camera.position.copy(app.scene.toWorldCoordinates(s.pos));
		app.controls.target.copy(app.scene.toWorldCoordinates(s.lookAt));
	}
	else {
		app.camera.position.copy(app.scene.toWorldCoordinates(s));
		app.controls.target.copy(app.scene.toWorldCoordinates({ x: s.fx, y: s.fy, z: s.fz }));
	}
	app.camera.lookAt(app.controls.target);
	app.render();
}

export function adjustCameraPos() {
	if (conf.autoAdjustCameraPos) {
		app.adjustCameraPosition();
	}
	app.render();
}

//// lights
export function changeLight(type) {
	app.scene.lightGroup.clear();
	app.scene.buildLights(conf.lights[type]);
	app.scene.dispatchEvent({ type: "lightChanged", light: type });
	app.render();
}

//// widgets
export function setNavigationEnabled(enabled) {
	if (enabled) {
		if (app.viewHelper === undefined) {
			app.buildViewHelper();
			app.viewHelper.render(app.renderer);
		}
	}
	else {
		if (app.viewHelper) {
			app.viewHelper.dispose();
			app.viewHelper = undefined;
		}
	}
	app.render();
}

export function setNorthArrowVisible(visible) {
	conf.northArrow.enabled = visible;
	if (visible) {
		app.buildNorthArrow();
		app.render();
	}
}

export function setNorthArrowColor(color: number) {
	conf.northArrow.color = color;
	app.buildNorthArrow();
	app.render();
}

export function setLayerOpacity(layerId, opacity) {
	app.scene.mapLayers[layerId].opacity = opacity;
}


//// wraps
const _initLoadingManager = app.initLoadingManager.bind(app);
const _render = app.render.bind(app);

app.initLoadingManager = () => {
	_initLoadingManager();

	app.loadingManager.onLoad = () => {
		app.loadingManager.isLoading = false;
		app.dispatchEvent({ type: "loadComplete" });	// dispath loadComplete instead of sceneLoaded
	};

	app.loadingManager.onProgress = undefined;
};

app.render = (immediate) => {
	if (!preview.renderEnabled) return;
	if (preview.noRenderDuringLoad && preview.isDataLoading) return;

	_render(immediate);

	if (immediate) tickCount++;
};
