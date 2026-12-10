// (C) 2026 Minoru Akagi
// SPDX-License-Identifier: MIT

import type { PyObj, PreviewData } from "./types.ts";

// must match Styx3D.gui.ipc.socketinterface
const TYPE_EVENT = "EVT";
const TYPE_COMMAND = "CMD";
const TYPE_REQUEST = "REQ";
const TYPE_RESPONSE = "RES";

// must match Styx3D.gui.ipc.ipc_const
const EVT_PAGE_LOAD_STARTED = "pageloadstart";
const EVT_PAGE_LOADED = "pageloaded";
const EVT_JS_ERROR_WARNING = "js_error";
const EVT_METHOD_INVOKED = "invoke";
const EVT_QUIT = "quit";			// NOT USED

const CMD_LOAD_DATA = "data";
const CMD_CLEAR_QUEUE = "clrq";
const CMD_REMOVE_LAYER_DATA = "rmlyr";
const CMD_RELOAD = "reload";
const CMD_DEV_TOOLS = "devtools";	// NOT USED
const CMD_GPU_INFO = "gpuinfo";		// NOT USED
const CMD_RESIZE = "resize";		// USED FOR TESTING

const REQ_RUN_SCRIPT = "run";
const REQ_SIZE = "size";


class SendDataSignal {
	private callbacks: Array<(data: PreviewData, viaQueue: boolean) => void> = [];

	connect(callback: (data: PreviewData, viaQueue: boolean) => void) {
		this.callbacks.push(callback);
	}

	emit(data: PreviewData, viaQueue: boolean) {
		for (const cb of this.callbacks) cb(data, viaQueue);
	}
}

const sendData = new SendDataSignal();
const dataQueue: PreviewData[] = [];
let loadingData = false;

function processNextData() {
	if (loadingData || !dataQueue.length) return;
	loadingData = true;
	sendData.emit(dataQueue.shift(), true);
}

function dataFinished(name: string) {
	invokeOnPython(name, []);
	loadingData = false;
	queueMicrotask(processNextData);
}

let ws: WebSocket;
const outgoingQueue: string[] = [];

function sendMessage(type: string, method: string, params: Record<string, unknown> = {}, id?: number) {
	const msg: Record<string, unknown> = { type, method, params };
	if (id !== undefined) msg.id = id;
	const json = JSON.stringify(msg);

	if (ws && ws.readyState === WebSocket.OPEN) {
		ws.send(json);
	} else {
		outgoingQueue.push(json);
	}
}

function invokeOnPython(name: string, args: unknown[]) {
	sendMessage(TYPE_EVENT, EVT_METHOD_INVOKED, { name, args });
}

function proxyMethod(name: string) {
	return (...args: unknown[]) => invokeOnPython(name, args);
}

const pyObj: PyObj = {
	sendData,

	emitInitialized: proxyMethod("emitInitialized"),
	showControls: proxyMethod("showControls"),
	emitDataLoaded: () => dataFinished("emitDataLoaded"),
	// LoadingManager still calls onLoad after itemError/itemEnd. Advance only there.
	emitDataLoadError: proxyMethod("emitDataLoadError"),
	emitSceneLoaded: proxyMethod("emitSceneLoaded"),
	emitScriptReady: proxyMethod("emitScriptReady"),
	emitRequestedRenderingFinished: proxyMethod("emitRequestedRenderingFinished"),

	showStatusMessage: proxyMethod("showStatusMessage"),

	requestTileData: proxyMethod("requestTileData")
};

globalThis.pyObj = pyObj;

function runScript(script: string) {
	try {
		return (0, eval)(script);		// indirect eval
	} catch (e) {
		console.error("Script execution failed:", e);
		return null;
	}
}

function handleMessage(raw: string) {
	let msg: { type: string; id?: number; method?: string; params?: Record<string, any> };
	try {
		msg = JSON.parse(raw);
	} catch {
		console.error("Received an invalid message:", raw);
		return;
	}

	const { type, id, method } = msg;
	const params = msg.params || {};

	switch (type) {
		case TYPE_COMMAND:
			switch (method) {
				case CMD_LOAD_DATA:
					if (params.viaQueue) {
						dataQueue.push(params.data);
						processNextData();
					} else sendData.emit(params.data, false);
					break;
				case CMD_CLEAR_QUEUE:
					dataQueue.length = 0;
					break;
				case CMD_REMOVE_LAYER_DATA:
					for (let i = dataQueue.length - 1; i >= 0; i--) {
						const data = dataQueue[i];
						if ((data.type === "layer" && data.id === params.jsLayerId) ||
							("layer" in data && data.layer === params.jsLayerId)) dataQueue.splice(i, 1);
					}
					break;
				case CMD_RELOAD:
					location.reload();
					break;
				case CMD_RESIZE:
					window.open(window.location.href, "_blank", `width=${params.width},height=${params.height}`);
					break;
			}
			break;

		case TYPE_REQUEST:
			if (method === REQ_RUN_SCRIPT) {
				const result = runScript(params.script);
				sendMessage(TYPE_RESPONSE, method, { result }, id);
			}
			else if (method === REQ_SIZE) {
				sendMessage(TYPE_RESPONSE, method, { width: window.innerWidth, height: window.innerHeight }, id);
			}
			break;

		case TYPE_EVENT:
			break;
	}
}

window.addEventListener("DOMContentLoaded", () => {
	document.getElementById("qgis-controls")?.addEventListener("click", () => pyObj.showControls());
});

window.addEventListener("load", () => {
	sendMessage(TYPE_EVENT, EVT_PAGE_LOADED, { ok: true });
});

window.addEventListener("error", (e) => {
	sendMessage(TYPE_EVENT, EVT_JS_ERROR_WARNING, {
		isError: true,
		message: e.message,
		lineNumber: e.lineno || -1,
		sourceID: e.filename || ""
	});
});

window.addEventListener("unhandledrejection", (e) => {
	sendMessage(TYPE_EVENT, EVT_JS_ERROR_WARNING, {
		isError: true, message: String(e.reason), lineNumber: -1, sourceID: "viewer"
	});
});

function connect() {
	ws = new WebSocket(`ws://${location.host}/ws`);

	ws.addEventListener("open", () => {
		sendMessage(TYPE_EVENT, EVT_PAGE_LOAD_STARTED);

		while (outgoingQueue.length) {
			ws.send(outgoingQueue.shift());
		}
	});

	ws.addEventListener("message", (e) => handleMessage(e.data));

	ws.addEventListener("close", () => {
		console.warn("Connection to QGIS was closed.");
		document.title = "[DISCONNECTED] " + document.title;
		(window as any).showMessageBar("Connection to Styx3D was lost. Use Open viewer in the QGIS control window to reconnect.", "closed");
	});

	ws.addEventListener("error", () => {
		console.error("WebSocket connection error.");
	});
}

connect();
