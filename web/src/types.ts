/*
These type definitions are incomplete and may contain inaccuracies
*/
import type * as THREE from "three";

import type { DEMMaterialType, LayerType, MaterialType, VectorMaterialType } from "./core.js";
import type { Scene } from "./scene.js";
import type { MapLayer } from "./layer/layer.js";
import type { DEMLayer } from "./layer/demlayer.js";
import type { LineLayer } from "./layer/linelayer.js";
export type { LayerType, MaterialType };

//// Data structures loaded into the application
export interface Point2 {
    x: number;
    y: number;
}

export interface Point3 {
    x: number;
    y: number;
    z: number;
}

export type Vec2 = [number, number];
export type Vec3 = [number, number, number];

export interface MapExtent {
    cx: number;
    cy: number;
    width: number;
    height: number;
}

/* Properties */
export interface SceneProperties {
	baseExtent: MapExtent;	 // map base extent in map coordinates. center is (cx, cy).
	origin: Point3;		     // origin of 3D world in map coordinates
	zScale: number;			 // vertical scale factor
    light: string;
    fog?: {
        color: number;
        density: number;
    };
    proj?: string;           // used for lat/lon display
}

export interface LayerProperties {
    type: LayerType;
    name: string;
    clickable: boolean;
    visible: boolean;
}

export interface DEMLayerProperties extends LayerProperties {
    type: "dem";
    dataType: "grid" | "mesh";
    mtlNames: string[];
    mtlIndex: number;
    sides?: {
        mtl: MaterialData;
        bottom: number;
    };
}

interface VectorLayerPropertiesBase extends LayerProperties {
    objType: string;
    fieldNames?: string[];
    label?: LabelProperties;
}

export interface PointLayerProperties extends VectorLayerPropertiesBase {
    type: "point";
    objType: "Point" | "Sphere" | "Cylinder" | "Cone" | "Box" | "Disk" | "Plane" | "Billboard";
}

export interface LineLayerProperties extends VectorLayerPropertiesBase {
    type: "line";
    objType: "Line" | "Thick Line" | "Pipe" | "Cone" | "Box" | "Wall";
}

export interface PolygonLayerProperties extends VectorLayerPropertiesBase {
    type: "polygon";
    objType: "Polygon" | "Extruded" | "Overlay";
}

export type VectorLayerProperties = PointLayerProperties | LineLayerProperties | PolygonLayerProperties;

interface LabelProperties {
    relative?: boolean;
    font?: string;
    size?: number;
    color?: string;
    olcolor?: string;
    bgcolor?: string;
    cncolor?: number;
    underline?: boolean;
}

/* Data */
interface BaseData {
    type: string;
}

/* Scene */
export interface SceneData extends BaseData {
    type: "scene";
    properties: SceneProperties;
    layers?: LayerData[];
}

/* Material and Model */
export interface MaterialImageData {
    url?: string;
    base64?: string;
}

interface MaterialDataBase<T extends MaterialType> {
    polygonOffset?: boolean;
    type: T;
    c?: number;         // color
    o?: number;         // opacity
    ds?: boolean | number;  // double-sided
    flat?: boolean | number;
    image?: MaterialImageData;
    t?: boolean | number;        // transparent
}

export interface DEMMaterialData extends MaterialDataBase<DEMMaterialType> {
    mtlIndex: number;
}

export interface VectorMaterialData extends MaterialDataBase<VectorMaterialType> {
    s?: number;         // point size
    dashed?: boolean | number;
    thickness?: number;
    metalness?: number;
    roughness?: number;
}

export type MaterialData = DEMMaterialData | VectorMaterialData;

/* Layer and Block */
export interface LayerData extends BaseData {
    type: "layer";
    id: number;
    properties?: LayerProperties;
}

export interface BlockData extends BaseData {
    type: "block";
    layer: number;
    block: number;
    progress?: number;
}

/* DEM layer, block, and tile */
export interface DEMLayerData extends LayerData {
    properties?: DEMLayerProperties;
    body?: {
        contents: DEMBlockData[] | DEMTileEntry[];      // export
    }
    tilesetParams?: TilesetParams;
}

export interface DEMGridData {
    grid: GridGeomDataB64 | GridGeomDataRef | GridGeomDataBinaryJSON | ParsedGridGeomData;
    translate: Vec3;
    zScale: number;
}

export interface DEMMeshData {
    mesh: MeshGeomDataB64 | MeshGeomDataRef | MeshGeomDataBinaryJSON | ParsedMeshGeomData;
    translate: Vec3;
    zScale: number;
}

export interface DEMBlockGridData extends BlockData {
    geometry: DEMGridData;
}

export interface DEMBlockMeshData extends BlockData {
    geometry: DEMMeshData;
}

export interface DEMBlockMaterialData extends BlockData {
    materials: DEMMaterialData[];
}

export interface DEMBlockGridMaterialData extends DEMBlockGridData, DEMBlockMaterialData {}
export interface DEMBlockMeshMaterialData extends DEMBlockMeshData, DEMBlockMaterialData {}

export type DEMBlockData = DEMBlockGridData | DEMBlockMeshData | DEMBlockMaterialData | DEMBlockGridMaterialData | DEMBlockMeshMaterialData;

export interface GridGeomDataB64 {
    array: Base64F32;
    columns: number;
    rows: number;
    extent: MapExtent;
    nodata?: Base64F32;
    segments?: number;
}

export interface GridGeomDataRef {
    url: string;
}

export interface GridGeomDataBinaryJSON {
    array: DataRefF32;
    columns: number;
    rows: number;
    extent: MapExtent;
    nodata?: DataRefF32;
    segments?: number;
}

export interface ParsedGridGeomData {
    array: Float32Array;     // DEM values
    columns: number;         // Number of columns of actual grid data
    rows: number;            // Number of rows of actual grid data
    extent: MapExtent;       // Extent of the plane in map coordinates
    nodata?: Float32Array1;  // No data value
    segments?: number;       // Segments of a tile side. When supplied, the grid is treated as a square tile.
}

export interface MeshGeomDataB64 {
    vertices: Base64F32;
    indices: Base64I32;
    uvs?: Base64F32;
    extent?: MapExtent;     // necessary for uv calculation
}

export interface MeshGeomDataRef {
    url: string;
}

export interface MeshGeomDataBinaryJSON {
    vertices: DataRefF32;
    indices: DataRefI32;
    uvs?: DataRefF32;
    extent?: MapExtent;
}

export interface ParsedMeshGeomData {
    vertices: Float32Array;
    indices: Uint32Array;
    uvs?: Float32Array;
    extent?: MapExtent;     // necessary for uv calculation
}

export interface DEMTileData {
    // Empty tile data is allowed when the tile contains no valid grid data.
    geometry?: DEMGridData;
    material?: DEMMaterialData;        // preview
    materials?: DEMMaterialData[];     // export
}

export interface DEMTileEntry extends DEMTileData {
    tileId: string;
}

export interface TilesetParams {
    boundingBox: {
        min: Vec3;
        max: Vec3;
    };
    gridResolution: number;
    gridCols: number;
    gridRows: number;
    maxLevel: number;
    tileSegments: number;
}

export interface Tileset {
    asset: {
        version: string;
    }
    geometricError: number;
    root: Tile;
}

export interface Tile {
    boundingVolume: {
        box: number[];
    };
    geometricError: number;
    parent?: Tile | null;
    children?: Tile[];
    content: {
        uri: string;
    }
    refine: "REPLACE" | "ADD";
}

export interface RuntimeTile extends Tile {
    engineData: any;
}

/* Vector layer and block */
export interface VectorLayerData extends LayerData {
    properties: VectorLayerProperties;
    body: {
        contents?: FeatureBlockData[] | FeatureBlockDataRef[];
        materials?: VectorMaterialData[];
    };
}

export interface FeatureBlockData extends BlockData {
    features: FeatureData[];
    featureCount: number;
    startIndex: number;
}

export interface FeatureBlockDataRef extends BlockData {
    url: string;
    featureCount: number;
}

export interface FeatureData {
    geom: GeomData | MeshData;
    mtl?: {
        idx: number;
        brdr?: number;
        edge?: number;
    };
    model?: number;
    prop?: Record<string, string | number>;
    lbl?: string;
    lh?: number;
}

export interface Feature extends FeatureData {
    objs?: RenderableObject[];
}

export type RenderableObject = THREE.Mesh<THREE.BufferGeometry, THREE.Material> | THREE.Line | THREE.Points | THREE.Sprite;

export interface GeomData {
    pts?: number[] | Vec3[];
    lines?: (number[] | Vec3[])[];
    polygons?: Vec2[][][];
    centroids?: Vec3[];
    r?: number;
    w?: number;
    h?: number;
    d?: number;
    l?: number;
    dd?: number;
    bh?: number;
    size?: number;
    scale?: number;
    rotateX?: number;
    rotateY?: number;
    rotateZ?: number;
    rotateO?: THREE.EulerOrder;
    url?: string;
}

export interface MeshData {
    autoUV?: boolean;
    reverseUV?: boolean;
    vertices: number[];
    indices: number[];
    centroids: (Vec3 | 0)[];
}

/* Tile data requested from web side */
export interface TileDataResponse extends BaseData {
    type: "tile";
    layer: number;
    url: string;
    data: DEMTileData;
}

interface CameraStateA {
    pos: Point3;
    lookAt: Point3;
}

interface CameraStateF {
    x: number;
    y: number;
    z: number;
    fx: number;
    fy: number;
    fz: number;
}

export type CameraState = CameraStateA | CameraStateF;

/* Preview requests, commands and signals */
export interface CameraStateData extends BaseData {
    type: "cameraState";
    state: CameraState;
}

export interface LabelsData extends BaseData {
    type: "labels";
    Header: string;
    Footer: string;
}

export interface SignalData extends BaseData {
    type: "signal";
    name: string;

    success?: boolean;
    is_scene?: boolean;

    layer?: number;
    mtlIndex?: number;
}

export type AppData =
    SceneData
    | DEMLayerData
    | VectorLayerData
    | DEMBlockData
    | FeatureBlockData
    | TileDataResponse;

export type PreviewData =
    AppData
    | CameraStateData
    | LabelsData
    | SignalData;


//// binary data
type BinaryDataType = "f32" | "I32";

interface Base64DataBase {
    __type__: BinaryDataType;
    compressed: boolean;
    data: string;
}

interface Base64F32 extends Base64DataBase {
    __type__: "f32";
}

interface Base64I32 extends Base64DataBase {
    __type__: "I32";
}

export type Base64Data = Base64F32 | Base64I32;

interface DataRefBase {
    __type__: BinaryDataType;
    compressed: boolean;
    offset: number;
    size: number;
}

interface DataRefF32 extends DataRefBase {
    __type__: "f32";
}

interface DataRefI32 extends DataRefBase {
    __type__: "I32";
}

type DataRef = DataRefF32 | DataRefI32;

/** Float32Array & { length: 1 } */
type Float32Array1 = Float32Array;


//// Interfaces for the app, gui, and modules objects
export interface App {
    /* core objects */
    loadingManager;
    camera;
    container;
    controls;
    renderer;
    scene: Scene;
    viewHelper;
    effect;

    /* state */
    width: number;
    height: number;
    sceneLoaded: boolean;
    labelVisible;
    _wireframeMode: boolean;
    selectedLayer;
    selectedObject;
    mouseDownPoint: THREE.Vector2;
    mouseUpPoint: THREE.Vector2;
    _clickTimer?: ReturnType<typeof setTimeout>;
    queryTargetPosition;
    cameraAction;
    eventListener;
    measure;

    /* functions */
    dispatchEvent(event);
    addEventListener(type, listener, prepend?: boolean);
    removeEventListener(type, listener);

    init(container: HTMLElement);
    initLoadingManager();

    loadFile(url: string, type: XMLHttpRequestResponseType): Promise<any>;
    loadJSONFile(url: string): Promise<void>;
    loadJSONBinaryFile(url: string): Promise<any>;
    loadSceneFile(url: string): Promise<Scene>;

    loadData(data: AppData): boolean;

    buildCamera(is_ortho?: boolean);
    setupControls(name?: string);
    buildNorthArrow(declination?: number);
    buildViewHelper();

    adjustCameraNearFar();
    adjustCameraPosition(force?);

    animate();
    start();
    pause();
    resume();

    render(immediate?: boolean);
    setIntervalRender(delay, repeat);
    updateControlsAndRender();
    renderNorthArrow();

    currentViewUrl();
    setCanvasSize(width, height);
    setLabelVisible(visible);
    setWireframeMode(wireframe);

    cleanView();
    highlightFeature(object);

    canvasClicked(e);
    intersectObjects(offsetX, offsetY);

    /* private */
    anim_timer;
    highlightObject;
    highlightMaterial;
    urlParams;
    queryMarker: THREE.Mesh;
}

export interface Gui {
    modules;

    /* sub-modules */
    popup;
    layerPanel;

    /* functions */
    init();
    clean();
    showHelp();
    showQueryResult(point, layer, obj, show_coords);
}

export interface Modules {
    THREE;
    BufferGeometryUtils;
    MapControls;
    OrbitControls;
    OutlineEffect;
    ViewHelper;
    meshline;
}

//// Interface for the pyObj
interface Signal<TArgs extends unknown[] = []> {
    connect(callback: (...args: TArgs) => void): void;
}

export interface PyObj {
    sendData: Signal<[data: PreviewData, viaQueue: boolean]>;

    emitInitialized(): void;
    showControls(): void;
    emitDataLoaded(): void;
    emitDataLoadError(): void;
    emitSceneLoaded(): void;
    emitScriptReady(scriptFileId: number): void;

    showStatusMessage(message: string, timeout_ms?: number): void;

    requestTileData(url: string): void;

    // dev
    emitRequestedRenderingFinished(): void;
};

//// Event map
export interface ObjectEventMap extends THREE.Object3DEventMap {
	renderRequest: {};
}

export interface SceneEventMap extends ObjectEventMap {
	cameraUpdateRequest: {
		pos: THREE.Vector3;
		focal: THREE.Vector3;
		near: number;
		far: number;
	};
	lightChanged: {
		light: string;
	};
}

export type Q3DEventListener = (...args: any[]) => void;
