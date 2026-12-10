import * as esbuild from "esbuild";

const minify = process.argv.includes("--minify");
const sourcemap = process.argv.includes("--sourcemap");
const watch = process.argv.includes("--watch");

const ctx = await esbuild.context({
    entryPoints: [
        "./web/src/Styx3D.ts",
        "./web/src/preview.ts",
        "./web/src/browserbridge.ts",
        "./web/src/standalone.ts"
    ],
    bundle: true,
    format: "esm",
    outdir: "./web/js/dist",
    external: ["lib/*", "three", "three/*", "./Styx3D.js"],
    minify,
    sourcemap,

    plugins: [{
        name: "build-logger",
        setup(build) {
            build.onEnd(result => {
                const now = new Date().toLocaleTimeString();

                if (result.errors.length) {
                    console.error(`[${now}] Build failed`);
                } else {
                    console.log(`[${now}] Build succeeded`);
                }
            });
        }
    }]
});

if (watch) {
    await ctx.watch();
    console.log("Watching for changes...");
} else {
    try {
        await ctx.rebuild();
    } catch (error) {
        console.error("Failed to build JavaScript files.", error);
        process.exitCode = 1;
    } finally {
        await ctx.dispose();
    }
}
