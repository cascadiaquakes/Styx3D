// SPDX-License-Identifier: MIT
import { app } from "./Styx3D.js";
import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";
import { Group } from "three";

function download(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
}

export async function exportScene(format: string) {
    if (!app.scene || app.loadingManager.isLoading) throw new Error("Wait for the scene to finish loading.");
    if (format === "png") {
        app.render(true);
        const blob = await new Promise<Blob>((resolve, reject) => {
            app.renderer.domElement.toBlob(blob => blob ? resolve(blob) : reject(new Error("Image capture failed.")), "image/png");
        });
        download(blob, "Styx3D.png");
        return;
    }
    if (format !== "glb" && format !== "gltf") throw new Error("Unknown export format.");
    // Clone layer groups so navigation helpers, query markers and lights are excluded.
    const root = new Group();
    // Convert the viewer's Z-up coordinates to glTF's Y-up convention.
    root.rotation.x = -Math.PI / 2;
    app.scene.forEachLayer(layer => {
        if (!layer.visible) return;
        const objects = layer.objectGroup.clone(true);
        objects.name = layer.properties.name;
        root.add(objects);
    });
    root.updateMatrixWorld(true);
    const result = await new GLTFExporter().parseAsync(root, { binary: format === "glb", onlyVisible: true });
    download(new Blob([result instanceof ArrayBuffer ? result : JSON.stringify(result)], {
        type: format === "glb" ? "model/gltf-binary" : "model/gltf+json"
    }), "Styx3D." + format);
}

export function setupExports() {
    document.querySelectorAll<HTMLButtonElement>("[data-export]").forEach(button => {
        button.addEventListener("click", async () => {
            button.disabled = true;
            try {
                await exportScene(button.dataset.export);
            } catch (error) {
                window.alert("Export failed: " + error.message);
            } finally {
                button.disabled = false;
            }
        });
    });
}
