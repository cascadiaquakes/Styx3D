Styx3D usage guide
==================

Styx3D displays terrain, geological cross-sections, faults, stratigraphic
horizons and earthquake hypocenters in an interactive 3D browser view linked
to QGIS. This guide describes Styx3D |release|.

The guide is included with the plugin and works offline. Open it from
**Help → Usage guide** in the Styx3D control window. The controls popup in the
browser also contains a link to this guide.

.. contents:: In this guide
   :local:
   :depth: 1

.. _getting-started:

Open the viewer
---------------

1. Open your QGIS project and add the layers you want to view. For geological
   work, set the **project CRS** to a suitable projected coordinate system.
2. Choose **Web → Styx3D**. A separate QGIS control window opens, and your
   default browser opens the 3D scene.
3. On a new scene, supported layers that are visible in QGIS start enabled.
   If you have previously saved Styx3D settings, that scene configuration
   takes precedence.
4. Check or uncheck layers in the Styx3D control window to show or hide their
   3D objects. Double-click a layer, or right-click it and choose
   **Properties...**, to configure its geometry and appearance. Use **Apply**
   to update the scene while keeping the dialog open, or **OK** to apply
   and close it.

There are two windows to work with: QGIS holds the data and layer/scene
settings; the browser displays the 3D view. The browser's **Layers & scene
settings (QGIS)** button brings the control window forward.

Keep QGIS open while using the live viewer. Closing the Styx3D control window
hides it; the browser stays connected. Use **Layers & scene settings (QGIS)**
in the browser or **Web → Styx3D** in QGIS to show the controls again.
**Viewer → End viewer session** stops the connection and releases the scene
builder. Unloading the plugin or closing the QGIS project also ends the session.

Closing the browser does not end the QGIS session. To reopen or reconnect it,
choose **Viewer → Open viewer in browser**. **Viewer → Refresh scene** rebuilds
the view using the current QGIS map canvas settings and extent.

.. _dem-layer:

Terrain
-------

Styx3D treats single-band, GDAL-backed raster layers as elevation models.
The raster's cell values supply elevation; its map colors do not define height.
An ordinary multiband image can be used as a map texture rather than as a DEM.

Double-click the terrain layer in the control window. Under **DEM Structure**,
choose the level of detail appropriate to the data:

* **Simple (bilinear resampling)** creates a resampled terrain grid. Start
  here while setting up a scene; increasing grid resolution increases detail
  and processing cost.
* **Tiles (single resolution)** splits the terrain into tiles at one resolution.
* **Pyramid tiles (multi-resolution)** loads terrain detail according to the
  camera view. Allow requested tiles to finish loading before capturing a model.

The terrain's material settings choose its map appearance: the QGIS map canvas,
selected map layers, an image file or a solid color. These textures are separate
from the elevation values. Larger texture images improve appearance at the cost
of memory and build time. Options for sides, bottom altitude and clipping affect
the terrain mesh rather than the source raster.

Use **Scene → Add flat plane** when a horizontal reference surface is sufficient.
It does not replace the elevations in your source data.

.. _vector-layer:

Vector layers and elevation
---------------------------

Point, line and polygon layers are configured in their layer properties.
**Shape → Type** selects how the features are represented. For example,
a point symbol can represent an earthquake hypocenter, and **Polygon** preserves
a cross-section surface rather than draping it onto terrain.

Under **Z Coordinate**:

* **Mode → Absolute** uses the specified elevation independently of a terrain
  layer. Use this for geometry whose Z values are already elevations or depths
  in your intended vertical reference.
* A **Relative to** terrain-layer mode adds an offset above or below that
  terrain. Use it when you intend features to follow a terrain surface.
* **Z value** reads the geometry's Z coordinates; it is available only for
  layers that actually store Z. **M value** uses stored measures when present.
  **Expression** supplies heights from a constant, field or expression.
* When using Z or M values, the adjacent expression is an **Addend**. Leave it
  at zero when you want the stored values unchanged.

Check vertical units and sign conventions. Positive scene Z is up. A dataset
storing depth as positive numbers may need conversion to negative elevation.
QGIS's horizontal reprojection should not be assumed to convert depth units or
vertical datums. Use compatible horizontal and vertical units before comparing
positions or measurements.

The **Features** settings can limit output to the scene's base extent and,
where supported, clip geometries. **Show attributes**, **Show labels** and
**Clickable** control feature information, labels and picking. A layer's
Styx3D styling can differ from its 2D QGIS styling.

.. _cross-sections:

Geological cross-sections
-------------------------

A section image needs a polygon surface to place it on. A georeferenced 2D
image alone does not define a vertical cross-section in 3D.

1. Prepare a polygon layer with the section's horizontal position and vertex
   elevations stored as Z values. Set the project CRS to a projected CRS.
2. Open the layer's properties in Styx3D and choose **Shape → Type → Polygon**.
3. Set **Z Coordinate → Mode → Absolute**, select **Z value**, and use a zero
   addend if the geometry already contains the desired elevations.
4. In **Material → Texture Image**, choose **File path or URL** and select an
   image, or use a field/expression supplying the image path for each feature.
   A field such as ``image_path`` lets different section polygons have
   different images. Keep local images at accessible paths.
5. Apply the settings and inspect the section from both sides. If its
   left-to-right orientation is reversed, enable **Reverse UV Mapping**.

.. figure:: ../docs/images/texture-settings.png
   :alt: Polygon material settings with Texture Image and Reverse UV Mapping

   An image-path field supplies a texture for each section feature.

The image stretches across the polygon's horizontal range and elevation range.
For vertical sections, image width follows the wider horizontal coordinate axis
and image height follows Z. **Reverse UV Mapping** flips the image horizontally;
it does not change the geometry or invert the image vertically.

Trim unnecessary borders from the image and make the polygon match the section's
physical bounds. The mapping does not use control points or perform image
georeferencing. Curved or non-planar sections are projected rather than unwrapped
along their full length; use separate planar section polygons when that
assumption is unsuitable.

.. _scene-settings:

Scene settings
--------------

Choose **Scene → Scene settings…** for settings shared by all layers.

* **Base Extent** determines the horizontal area of the scene. Use the map
  canvas extent while exploring, or a fixed extent for a repeatable view.
  Feature filtering and terrain clipping can depend on this extent.
* **World Coordinates → Z exaggeration** scales the displayed vertical
  dimension. Start at 1 when checking geometry and use exaggeration deliberately.
  The scene origin is used for local coordinates; it does not rewrite the
  coordinates stored in your QGIS layers.
* Background, lighting, fog, materials and outline settings change appearance.
* Coordinate display can show project-map coordinates, latitude/longitude,
  or no coordinate display.

Use **View → Perspective** or **View → Orthographic** to switch the camera
projection. Orthographic viewing removes perspective size differences;
it does not flatten the geometry. **View → Navigation widget** toggles the
orientation widget in the browser.

.. _north-arrow-dialog:

North arrow
~~~~~~~~~~~

Choose **Scene → North arrow…** to set the north arrow's visibility and color.
It is a scene decoration; it does not rotate your data or replace checking
the project's CRS and section orientation.

.. _controls:

Viewing and measuring
---------------------

**View → Map controls** is the default interaction mode.
**View → Orbit controls** changes the mouse/touch mappings. In either mode,
**Help → Viewer controls** or the **I** key opens the browser's quick reference.
The tables below are built from those same reference files.

Pan moves the view across the scene. Orbit rotates the camera around its target.
Look around changes the viewing direction while keeping the camera position.

.. _map-controls:

Map controls
~~~~~~~~~~~~

.. controls-reference:: Map

.. _orbit-controls:

Orbit controls
~~~~~~~~~~~~~~

.. controls-reference:: Orbit

Click a clickable feature to show its coordinates, layer and exported attributes.
The information popup includes actions to zoom to the picked point or layer.
Choose **Measure distance** in that popup, then click surfaces to add points.
Use **Backspace** or a right-click to remove the last point. The distance panel
is labelled in metres and compensates for scene vertical exaggeration. Use
metre-based project coordinates and elevations: the measurement tool does not
convert coordinate units or vertical datums.

.. _settings:

Save and load scene settings
----------------------------

The QGIS project stores the project and its data sources. Styx3D stores its
scene configuration separately, including enabled layers and their properties.
For a saved project, the default file is the project filename followed by
``.gdvsettings``; for example, ``sections.qgz.gdvsettings``. The control window
attempts to save these settings when it closes and loads them on a later launch.

Use **Viewer → Save scene settings…** to save explicitly or choose a separate
settings file. **Viewer → Load scene settings…** loads one. For an unsaved QGIS
project, save the project or explicitly save a settings file to retain the scene.
Settings reference existing layers and image paths; they do not bundle the data.

**Viewer → Clear scene settings** resets the scene configuration. Save a copy
first if you want to return to the previous setup.

The load dialog also accepts modern upstream Qgis2threejs ``.qto3settings`` files.
Unsupported upstream options are not part of Styx3D's workflow. Styx3D saves its
own ``.gdvsettings`` file rather than overwriting upstream settings.

.. _exports:

Export the view or scene
------------------------

Wait for the scene to finish loading before exporting.

PNG image
~~~~~~~~~

Use **Save PNG** in the browser toolbar. The image captures the rendered 3D
canvas at its current resolution. HTML labels, popups and panels are not part
of that canvas capture. Browser download settings determine the destination.

GLB or glTF model
~~~~~~~~~~~~~~~~~

Use **Save GLB** or **Save glTF** in the browser toolbar. These contain the
visible, currently loaded layer geometry and textures. GLB is a binary file;
the glTF export embeds its buffers and textures in one JSON file.

Model coordinates are local to the scene origin, rather than a complete GIS
coordinate-reference-system description. The model includes the scene's vertical
exaggeration. Pyramid terrain contributes the tiles currently loaded in the
browser; use web-scene export when you need the complete configured terrain.

Standalone web scene
~~~~~~~~~~~~~~~~~~~~

Choose **Viewer → Export web scene (ZIP)…** in the QGIS control window.
This builds an independent viewer with the enabled layers and their data,
terrain and textures. It does not require QGIS once exported.

Extract the entire archive. In that directory, run the command provided in its
``README.txt``::

   python3 -m http.server 8000 --bind 127.0.0.1

Then open ``http://127.0.0.1:8000/``. Alternatively, upload the extracted files
to a static web host. Opening the exported scene's HTML directly as a local
file is not supported. The bundled usage guide itself can be opened as a local
HTML file; it does not need this server.

.. _troubleshooting:

Troubleshooting
---------------

Nothing appears
~~~~~~~~~~~~~~~

Check that the layer is supported, checked in the Styx3D control window and
inside the scene's base extent. Inspect **Z Coordinate** settings and try
**View → Reset camera**. For terrain, check raster elevation values and NoData.
Use a browser with WebGL2 enabled.

Features appear at the wrong height
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Check **Absolute** versus terrain-relative mode, **Z value** versus expression,
any addend, depth sign, vertical units and scene Z exaggeration. A layer that
looks correct in a 2D map may still have missing or incorrect Z coordinates.

Texture is missing or reversed
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Confirm the shape type is **Polygon**, the image-path expression evaluates to
a usable path/URL for that feature, and the image is accessible. Try a local
image first. Remote images depend on network availability and browser access
rules. Use **Reverse UV Mapping** only for a horizontal flip. For stretched
images, compare the polygon's physical bounds with the image bounds and
review the planar-section assumptions in :ref:`cross-sections`.

Viewer is disconnected or out of date
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Keep the QGIS project open; the control window can be hidden. Choose
**Viewer → Open viewer in browser** to reconnect, or **Viewer → Refresh scene**
to rebuild after changes in QGIS. Use **Layers & scene settings (QGIS)** in the
browser to find a control window hidden behind other windows.

Scope
~~~~~

Styx3D focuses on geological scenes in an external browser. Upstream animation,
imported 3D models, point-cloud viewers, custom elevation-provider plugins and
Qt WebEngine viewers are not part of this plugin. Report reproducible problems
through the repository's issue tracker, including the Styx3D/QGIS versions,
project CRS, layer type and the settings involved.
