import type { App, Gui, Modules, PyObj } from "./types.ts";
import type { Config } from "./conf.ts";

declare global {
    // For testing: exposed in core.ts
    var __styx3d: {
        app: App;
        conf: Config;
        gui: Gui;
        modules: Modules;
    };

    const proj4: typeof import("proj4");

    var pyObj: PyObj;
}
