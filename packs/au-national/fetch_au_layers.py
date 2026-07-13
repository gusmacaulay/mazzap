#!/usr/bin/env python3
"""Australian source catalogue and ingest command helper."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import textwrap
import urllib.parse
import urllib.request
from pathlib import Path


TERN_KEY_ENV = "TERN_DATA_API_KEY"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
WCS_URL = "https://geoserver.tern.org.au/geoserver/wcs"
OVERPASS_URL = os.environ.get("OVERPASS_URL", "https://overpass-api.de/api/interpreter")


SLGA_WCS_LAYERS = {
    "clay": {
        "id": "slga_clay",
        "coverage": "slga__cly_ev_n_p_au_trn_n_20210902",
        "label": "SLGA clay",
        "value_kind": "soil_clay",
        "value_unit": "percent",
        "description": "Soil and Landscape Grid of Australia clay estimated value from TERN GeoServer WCS.",
    },
    "sand": {
        "id": "slga_sand",
        "coverage": "slga__snd_ev_n_p_au_trn_n_20210902",
        "label": "SLGA sand",
        "value_kind": "soil_sand",
        "value_unit": "percent",
        "description": "Soil and Landscape Grid of Australia sand estimated value from TERN GeoServer WCS.",
    },
    "silt": {
        "id": "slga_silt",
        "coverage": "slga__slt_ev_n_p_au_trn_n_20210902",
        "label": "SLGA silt",
        "value_kind": "soil_silt",
        "value_unit": "percent",
        "description": "Soil and Landscape Grid of Australia silt estimated value from TERN GeoServer WCS.",
    },
    "organic_carbon": {
        "id": "slga_organic_carbon",
        "coverage": "slga__soc_ev_n_p_au_trn_n_20220727",
        "label": "SLGA organic carbon",
        "value_kind": "soil_organic_carbon",
        "description": "Soil and Landscape Grid of Australia soil organic carbon estimated value from TERN GeoServer WCS.",
    },
    "available_water_capacity": {
        "id": "slga_available_water_capacity",
        "coverage": "slga__awc_ev_n_p_au_trn_n_20210614",
        "label": "SLGA available water capacity",
        "value_kind": "available_water_capacity",
        "description": "Soil and Landscape Grid of Australia available water capacity estimated value from TERN GeoServer WCS.",
    },
    "bulk_density": {
        "id": "slga_bulk_density",
        "coverage": "slga__bdw_ev_n_p_au_trn_n_20230607",
        "label": "SLGA bulk density",
        "value_kind": "bulk_density",
        "description": "Soil and Landscape Grid of Australia bulk density estimated value from TERN GeoServer WCS.",
    },
    "depth_of_soil": {
        "id": "slga_depth_of_soil",
        "coverage": "slga__des_ev_n_p_au_trn_c_20190901",
        "label": "SLGA depth of soil",
        "value_kind": "depth_of_soil",
        "description": "Soil and Landscape Grid of Australia depth of soil estimated value from TERN GeoServer WCS.",
    },
    "drained_upper_limit": {
        "id": "slga_drained_upper_limit",
        "coverage": "slga__dul_ev_n_p_au_trn_n_20210614",
        "label": "SLGA drained upper limit",
        "value_kind": "drained_upper_limit",
        "description": "Soil and Landscape Grid of Australia drained upper limit estimated value from TERN GeoServer WCS.",
    },
    "lower_limit_15bar": {
        "id": "slga_lower_limit_15bar",
        "coverage": "slga__l15_ev_n_p_au_trn_n_20210614",
        "label": "SLGA 15 bar lower limit",
        "value_kind": "lower_limit_15bar",
        "description": "Soil and Landscape Grid of Australia 15 bar lower limit estimated value from TERN GeoServer WCS.",
    },
    "cation_exchange_capacity": {
        "id": "slga_cation_exchange_capacity",
        "coverage": "slga__cec_ev_n_p_au_trn_n_20220826",
        "label": "SLGA cation exchange capacity",
        "value_kind": "cation_exchange_capacity",
        "description": "Soil and Landscape Grid of Australia cation exchange capacity estimated value from TERN GeoServer WCS.",
    },
}


CATALOG = [
    {
        "id": "dea_land_cover",
        "label": "DEA Land Cover",
        "category": "Satellite / land cover",
        "kind": "manual_or_dea",
        "source": "Digital Earth Australia",
        "url": "https://knowledge.dea.ga.gov.au/data/",
        "description": "National land-cover product from Digital Earth Australia.",
        "uses": "Broad land-cover context, clearing/cropping checks, and baseline atlas drape.",
        "ingest": {"id": "dea_land_cover", "value_kind": "class",
                   "value_classification": "categorical"},
    },
    {
        "id": "dea_fractional_cover",
        "label": "DEA Fractional Cover",
        "category": "Satellite / ground cover",
        "kind": "manual_or_dea",
        "source": "Digital Earth Australia",
        "url": "https://knowledge.dea.ga.gov.au/data/",
        "description": "Photosynthetic vegetation, non-photosynthetic vegetation and bare-soil fractions.",
        "uses": "Ground-cover monitoring, bare-soil exposure and erosion-risk context.",
        "children": ["dea_fractional_cover_pv", "dea_fractional_cover_npv",
                     "dea_fractional_cover_bs"],
    },
    {
        "id": "dea_water_observations",
        "label": "DEA Water Observations",
        "category": "Water / satellite",
        "kind": "manual_or_dea",
        "source": "Digital Earth Australia",
        "url": "https://knowledge.dea.ga.gov.au/data/",
        "description": "Water presence and water-observation statistics from DEA.",
        "uses": "Farm dam persistence, floodplain wetness, drainage validation and waterlogging context.",
        "ingest": {"id": "dea_water_observations", "value_kind": "water observation"},
    },
    {
        "id": "slga_soils",
        "label": "Soil and Landscape Grid of Australia",
        "category": "Soils",
        "kind": "wcs_public",
        "source": "TERN / SLGA",
        "url": "https://esoil.io/TERNLandscapes/Public/Pages/SLGA/index.html",
        "description": "National soil and landscape attributes at about 90 m resolution. Several rasters are publicly accessible through TERN GeoServer WCS.",
        "uses": "Texture, organic carbon, available water capacity, depth constraints and terrain covariates.",
        "children": sorted(SLGA_WCS_LAYERS.keys()),
    },
    {
        "id": "abares_clum",
        "label": "ABARES Catchment Scale Land Use of Australia",
        "category": "Agriculture / land use",
        "kind": "download",
        "source": "ABARES ACLUMP / CLUM",
        "url": "https://www.agriculture.gov.au/abares/aclump/land-use/data-download",
        "description": "Catchment-scale Australian land use and selected commodity mapping.",
        "uses": "Paddock context, agricultural-use classes, commodity context and surrounding-land-use queries.",
        "ingest": {"id": "abares_clum", "value_kind": "land use",
                   "value_classification": "categorical"},
    },
    {
        "id": "geofabric",
        "label": "Australian Hydrological Geospatial Fabric",
        "category": "Hydrology",
        "kind": "download",
        "source": "Bureau of Meteorology",
        "url": "https://www.bom.gov.au/water/geofabric/",
        "description": "Rivers, water bodies, catchments, aquifers and monitoring-point relationships.",
        "uses": "Drainage context, catchment naming, water flow relationships and stream analysis.",
        "children": ["geofabric_flowlines", "geofabric_waterbodies",
                     "geofabric_catchments"],
    },
    {
        "id": "nvis",
        "label": "National Vegetation Information System",
        "category": "Vegetation / ecology",
        "kind": "download",
        "source": "DCCEEW",
        "url": "https://www.dcceew.gov.au/environment/environment-information-australia/national-vegetation-information-system",
        "description": "Extant and pre-1750 native vegetation, dominant species, structure and growth form.",
        "uses": "Vegetation-community context, biodiversity review, canopy interpretation and restoration planning.",
        "children": ["nvis_extant", "nvis_pre1750"],
    },
    {
        "id": "ibra_regions",
        "label": "IBRA regions and subregions",
        "category": "Ecology / regional context",
        "kind": "download",
        "source": "DCCEEW",
        "url": "https://www.dcceew.gov.au/environment/land/nrs/science/ibra",
        "description": "Australia's bioregional framework: 89 bioregions and 419 subregions in IBRA 7.1.",
        "uses": "Regional ecological context for vegetation, soils, climate and conservation questions.",
        "ingest": {"id": "ibra_regions", "value_kind": "bioregion"},
    },
    {
        "id": "capad",
        "label": "Collaborative Australian Protected Areas Database",
        "category": "Conservation / tenure",
        "kind": "download",
        "source": "DCCEEW",
        "url": "https://www.dcceew.gov.au/environment/land/nrs/science/capad",
        "description": "Protected-area boundaries and attributes compiled from jurisdictions.",
        "uses": "Protected-area proximity, conservation status and management-context queries.",
        "ingest": {"id": "capad", "value_kind": "protected area"},
    },
    {
        "id": "state_imagery",
        "label": "State or licensed aerial imagery",
        "category": "Imagery",
        "kind": "bring_your_own",
        "source": "State/territory portals, councils, drone orthomosaics or licensed providers",
        "description": "Farm-scale orthophoto source when DEA/Sentinel resolution is not enough.",
        "uses": "Primary visual drape for paddock, infrastructure, tree-line and water-point inspection.",
    },
    {
        "id": "farm_operational_layers",
        "label": "Farm operational layers",
        "category": "Private farm data",
        "kind": "bring_your_own",
        "source": "Landholder records",
        "description": "Paddock boundaries, soil tests, yield maps, crop history, irrigation assets and sensor locations.",
        "uses": "The operational truth layer for an agricultural digital twin.",
    },
    {
        "id": "osm_context",
        "label": "OpenStreetMap roads and structures",
        "category": "Infrastructure / context",
        "kind": "overpass",
        "source": "OpenStreetMap / Overpass API",
        "url": "https://overpass-api.de/",
        "description": "Roads, building footprints, waterways, water polygons and land-use polygons from OpenStreetMap.",
        "uses": "Access context, visible roads/buildings/water, and basic infrastructure entities where OSM coverage is good.",
        "children": ["osm_roads", "osm_buildings", "osm_waterways", "osm_water", "osm_landuse"],
    },
]


def _find(item_id):
    for item in CATALOG:
        if item["id"] == item_id:
            return item
    raise SystemExit(f"unknown Australian layer id: {item_id}")


def catalog_json():
    out = []
    has_tern = bool(os.environ.get(TERN_KEY_ENV))
    for item in CATALOG:
        row = dict(item)
        if row.get("key_env") == TERN_KEY_ENV:
            row["key_present"] = has_tern
        out.append(row)
    return out


def print_catalog(as_json=False):
    if as_json:
        print(json.dumps({"layers": catalog_json()}, indent=2))
        return
    print("Australian source catalogue\n")
    for item in catalog_json():
        key = ""
        if item.get("key_env"):
            key = " key:present" if item.get("key_present") else f" key:${item['key_env']} missing"
        print(f"- {item['id']} [{item['kind']}]{key}")
        print(f"  {item['label']} - {item['description']}")
        if item.get("url"):
            print(f"  {item['url']}")


def print_ingest_template(item_id, source_path, data_dir):
    item = _find(item_id)
    ingest = dict(item.get("ingest") or {"id": item_id})
    layer_id = ingest.pop("id")
    parts = [
        "npm run add-layer --", source_path,
        "--id", layer_id,
        "--label", json.dumps(item["label"]),
        "--description", json.dumps(item["description"]),
        "--uses", json.dumps(item["uses"]),
    ]
    if data_dir:
        parts.extend(["--data-dir", data_dir])
    for key, flag in (
        ("value_kind", "--value-kind"),
        ("value_unit", "--value-unit"),
        ("value_classification", "--value-classification"),
    ):
        if ingest.get(key):
            parts.extend([flag, ingest[key]])
    print(" ".join(parts))


def print_tern_note():
    note = f"""
    TERN / SLGA access

    TERN GeoServer exposes a useful subset of SLGA as public WCS GeoTIFF
    coverages, so no API key is needed for those layers:

      npm run fetch-au-layers -- fetch-slga --aoi farm_boundary.geojson \\
        --data-dir ./twins/farm/data --layers clay,sand,organic_carbon

    Available WCS layer keys:

      {", ".join(sorted(SLGA_WCS_LAYERS))}

    If you later get a TERN Data API key, keep it in ${TERN_KEY_ENV}; it may
    still be useful for COG/API products not published through GeoServer WCS
    (for example, products absent from the current WCS catalogue).

      npm run add-layer -- slga_ph_0_5cm.tif --id slga_ph --label "SLGA soil pH" \\
        --value-kind soil_ph --value-classification continuous --data-dir ./twins/mine/data
    """
    print(textwrap.dedent(note).strip())


def bbox_from_aoi(path):
    try:
        from osgeo import ogr, osr
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f"--aoi needs GDAL/OGR Python bindings: {e}") from e
    ds = ogr.Open(path)
    if ds is None:
        raise SystemExit(f"could not open AOI: {path}")
    lyr = ds.GetLayer(0)
    src = lyr.GetSpatialRef()
    dst = osr.SpatialReference()
    dst.ImportFromEPSG(4326)
    dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    ct = None
    if src:
        src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        ct = osr.CoordinateTransformation(src, dst)
    minx = miny = float("inf")
    maxx = maxy = float("-inf")
    for feat in lyr:
        geom = feat.GetGeometryRef()
        if geom is None:
            continue
        geom = geom.Clone()
        if ct:
            geom.Transform(ct)
        e = geom.GetEnvelope()
        minx, maxx = min(minx, e[0]), max(maxx, e[1])
        miny, maxy = min(miny, e[2]), max(maxy, e[3])
    if not all(v != float("inf") and v != float("-inf") for v in (minx, miny, maxx, maxy)):
        raise SystemExit(f"AOI has no usable geometry: {path}")
    return minx, miny, maxx, maxy


def parse_bbox(text):
    try:
        vals = [float(v.strip()) for v in text.split(",")]
    except ValueError as e:
        raise SystemExit("--bbox must be minLon,minLat,maxLon,maxLat") from e
    if len(vals) != 4 or vals[0] >= vals[2] or vals[1] >= vals[3]:
        raise SystemExit("--bbox must be minLon,minLat,maxLon,maxLat")
    return tuple(vals)


def wcs_url(coverage, bbox):
    min_lon, min_lat, max_lon, max_lat = bbox
    params = [
        ("service", "WCS"),
        ("version", "2.0.1"),
        ("request", "GetCoverage"),
        ("coverageId", coverage),
        ("format", "image/tiff"),
        ("subset", f"Lat({min_lat},{max_lat})"),
        ("subset", f"Long({min_lon},{max_lon})"),
    ]
    return WCS_URL + "?" + urllib.parse.urlencode(params)


def fetch_url(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    urllib.request.urlretrieve(url, dest)
    with open(dest, "rb") as fh:
        magic = fh.read(4)
    if magic[:2] not in (b"II", b"MM"):
        with open(dest, "rb") as fh:
            msg = fh.read(300).decode("utf-8", "replace")
        raise SystemExit(f"WCS did not return a TIFF for {dest}: {msg}")


def run_add_layer(spec, tif, data_dir):
    abs_data_dir = os.path.abspath(data_dir)
    cmd = [
        sys.executable,
        os.path.join(PROJECT, "scripts", "add_layer.py"),
        tif,
        "--id", spec["id"],
        "--label", spec["label"],
        "--description", spec["description"],
        "--uses", "Soil context from TERN GeoServer SLGA WCS, clipped to the requested AOI.",
        "--value-kind", spec["value_kind"],
        "--value-classification", "continuous",
        "--data-dir", abs_data_dir,
    ]
    if spec.get("value_unit"):
        cmd.extend(["--value-unit", spec["value_unit"]])
    env = dict(os.environ, TWIN_DATA_DIR=abs_data_dir)
    subprocess.run(cmd, check=True, env=env)


def require_twin_ready(data_dir):
    missing = []
    for rel in ("georef.json", os.path.join("terrain", "grid.json")):
        if not os.path.exists(os.path.join(data_dir, rel)):
            missing.append(rel)
    if missing:
        raise SystemExit(
            "target data dir is not an initialized twin yet; missing "
            + ", ".join(missing)
            + ". Build terrain first, e.g. `npm run ingest-dem -- dem.tif "
              "--aoi farm_boundary.geojson --data-dir "
            + data_dir
            + " --name \"Australian farm\"`, or pass --no-add-layer to only "
              "download SLGA GeoTIFFs.")


def fetch_slga(args):
    bbox = parse_bbox(args.bbox) if args.bbox else bbox_from_aoi(args.aoi)
    data_dir = os.path.abspath(args.data_dir)
    if not args.no_add_layer:
        require_twin_ready(data_dir)
    layer_keys = [s.strip() for s in args.layers.split(",") if s.strip()]
    unknown = [k for k in layer_keys if k not in SLGA_WCS_LAYERS]
    if unknown:
        raise SystemExit(f"unknown SLGA layer key(s): {', '.join(unknown)}")
    out_dir = os.path.join(data_dir, "sources", "tern_slga")
    for key in layer_keys:
        spec = SLGA_WCS_LAYERS[key]
        url = wcs_url(spec["coverage"], bbox)
        tif = os.path.join(out_dir, spec["id"] + ".tif")
        if args.print_urls:
            print(f"{key}: {url}")
            continue
        print(f"[slga] fetching {key} -> {tif}", flush=True)
        fetch_url(url, tif)
        if not args.no_add_layer:
            run_add_layer(spec, tif, args.data_dir)


def _way_coords(way):
    coords = []
    for p in way.get("geometry") or []:
        if "lon" in p and "lat" in p:
            coords.append([float(p["lon"]), float(p["lat"])])
    return coords


def _closed_polygon(coords):
    if len(coords) < 4:
        return None
    if coords[0] != coords[-1]:
        coords = coords + [coords[0]]
    return {"type": "Polygon", "coordinates": [coords]}


def _line(coords):
    if len(coords) < 2:
        return None
    return {"type": "LineString", "coordinates": coords}


def _feature(way, geom, kind):
    tags = dict(way.get("tags") or {})
    tags["osm_id"] = way.get("id")
    tags["osm_type"] = way.get("type", "way")
    tags["kind"] = kind
    return {"type": "Feature", "geometry": geom, "properties": tags}


def _split_osm(osm):
    layers = {
        "osm_roads": [],
        "osm_buildings": [],
        "osm_waterways": [],
        "osm_water": [],
        "osm_landuse": [],
    }
    for el in osm.get("elements", []):
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        coords = _way_coords(el)
        if tags.get("highway"):
            geom = _line(coords)
            if geom:
                layers["osm_roads"].append(_feature(el, geom, "road"))
        if tags.get("building"):
            geom = _closed_polygon(coords)
            if geom:
                layers["osm_buildings"].append(_feature(el, geom, "building"))
        if tags.get("waterway"):
            geom = _line(coords)
            if geom:
                layers["osm_waterways"].append(_feature(el, geom, "waterway"))
        if tags.get("natural") == "water" or tags.get("water"):
            geom = _closed_polygon(coords)
            if geom:
                layers["osm_water"].append(_feature(el, geom, "water"))
        if tags.get("landuse"):
            geom = _closed_polygon(coords)
            if geom:
                layers["osm_landuse"].append(_feature(el, geom, "landuse"))
    return layers


def _write_geojson(path, features):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": features}, fh)


def _overpass_query(bbox):
    min_lon, min_lat, max_lon, max_lat = bbox
    south, west, north, east = min_lat, min_lon, max_lat, max_lon
    return f"""
[out:json][timeout:90];
(
  way["highway"]({south},{west},{north},{east});
  way["building"]({south},{west},{north},{east});
  way["waterway"]({south},{west},{north},{east});
  way["natural"="water"]({south},{west},{north},{east});
  way["water"]({south},{west},{north},{east});
  way["landuse"]({south},{west},{north},{east});
);
out geom tags;
"""


OSM_LAYER_META = {
    "osm_roads": {
        "label": "OSM roads",
        "description": "Road and track lines from OpenStreetMap.",
        "uses": "Access context and road/track proximity.",
        "default_visible": True,
        "kind": "road",
        "store_layer": "roads",
        "geom_type": "LINESTRING",
        "entity_prefix": "road",
        "entity_file": ("roads", "features.geojson"),
    },
    "osm_buildings": {
        "label": "OSM buildings",
        "description": "Building footprints from OpenStreetMap.",
        "uses": "Structure context and building proximity.",
        "kind": "building",
        "store_layer": "building_footprints",
        "geom_type": "POLYGON",
        "entity_prefix": "building",
        "entity_file": ("buildings", "footprints.geojson"),
    },
    "osm_waterways": {
        "label": "OSM waterways",
        "description": "Waterway lines from OpenStreetMap.",
        "uses": "Mapped drainage context.",
        "default_visible": True,
    },
    "osm_water": {
        "label": "OSM water",
        "description": "Water polygons from OpenStreetMap.",
        "uses": "Mapped dams, ponds and water bodies where OSM coverage is present.",
    },
    "osm_landuse": {
        "label": "OSM land use",
        "description": "Land-use polygons from OpenStreetMap.",
        "uses": "Surrounding land-use context where OSM coverage is present.",
    },
}


def _run_add_layer_for_geojson(layer_id, source_path, data_dir):
    meta = OSM_LAYER_META[layer_id]
    cmd = [
        sys.executable,
        os.path.join(PROJECT, "scripts", "add_layer.py"),
        source_path,
        "--id", layer_id,
        "--label", meta["label"],
        "--description", meta["description"],
        "--uses", meta["uses"],
        "--data-dir", os.path.abspath(data_dir),
    ]
    if meta.get("default_visible"):
        cmd.append("--default-visible")
    subprocess.run(cmd, check=True, env=dict(os.environ, TWIN_DATA_DIR=os.path.abspath(data_dir)))


def _copy_local_entity_file(layer_id, data_dir):
    meta = OSM_LAYER_META[layer_id]
    if "entity_file" not in meta:
        return None
    src = os.path.join(data_dir, "atlas", "local", layer_id + ".geojson")
    dst = os.path.join(data_dir, *meta["entity_file"])
    if os.path.exists(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(src) as fh:
            data = json.load(fh)
        _write_geojson(dst, data.get("features", []))
        return dst
    return None


def _register_entities(layer_id, data_dir):
    meta = OSM_LAYER_META[layer_id]
    if "store_layer" not in meta:
        return
    sys.path.insert(0, os.path.join(PROJECT, "scripts"))
    from osgeo import ogr  # noqa: PLC0415
    import twin_store  # noqa: PLC0415

    twin_store.DATA_DIR = os.path.abspath(data_dir)
    twin_store.STORE_PATH = os.path.join(twin_store.DATA_DIR, "twin.gpkg")
    twin_store.JOURNAL_DIR = os.path.join(twin_store.DATA_DIR, "journal")
    store = twin_store.Store(twin_store.STORE_PATH)
    run = store.begin_run("fetch_au_layers.py fetch-osm", inputs=[
        os.path.join(data_dir, "atlas", "local", layer_id + ".geojson")
    ])
    store.ensure_spatial_layer(meta["store_layer"], meta["geom_type"],
                               "entity_id TEXT UNIQUE, properties TEXT")
    local_path = os.path.join(data_dir, "atlas", "local", layer_id + ".geojson")
    fc = json.load(open(local_path))
    count = 0
    for feat in fc.get("features", []):
        props = feat.get("properties") or {}
        oid = props.get("osm_id") or count
        eid = f"{meta['entity_prefix']}:osm:{oid}"
        geom = ogr.CreateGeometryFromJson(json.dumps(feat.get("geometry")))
        if geom is None:
            continue
        store.upsert_entity(eid, meta["kind"], run)
        store.upsert_feature(meta["store_layer"], eid, geom.ExportToWkb(), props)
        store.observe(eid, "properties", props, run, source="OpenStreetMap")
        count += 1
    store.finish_run(run, notes=f"OpenStreetMap {layer_id}: {count} features")
    store.close()
    print(f"[osm] registered {count} {layer_id} entities in store")


def _scene_feature_count(path):
    if not os.path.exists(path):
        return 0
    try:
        data = json.load(open(path))
    except Exception:
        return 0
    return len(data.get("features") or [])


def _update_scene_entity_layers(data_dir):
    scene_path = os.path.join(data_dir, "scene.json")
    if not os.path.exists(scene_path):
        return
    scene = json.load(open(scene_path))
    roads_path = os.path.join(data_dir, "roads", "features.geojson")
    roads_count = _scene_feature_count(roads_path)
    roads_trails = scene.setdefault("roads_trails", {})
    if roads_count:
        roads_trails["status"] = "ready"
        roads_trails["roads_url"] = "/data/roads/features.geojson"
        roads_trails["road_count"] = roads_count

    buildings_path = os.path.join(data_dir, "buildings", "footprints.geojson")
    buildings_count = _scene_feature_count(buildings_path)
    buildings = scene.setdefault("buildings", {})
    if buildings_count:
        buildings["status"] = "ready"
        buildings["footprints_url"] = "/data/buildings/footprints.geojson"
        buildings["count"] = buildings_count

    json.dump(scene, open(scene_path, "w"), indent=2)
    if roads_count or buildings_count:
        print(f"[osm] updated scene.json: roads={roads_count}, buildings={buildings_count}")


def fetch_osm(args):
    bbox = parse_bbox(args.bbox) if args.bbox else bbox_from_aoi(args.aoi)
    data_dir = os.path.abspath(args.data_dir)
    if not args.no_add_layer:
        require_twin_ready(data_dir)
    query = _overpass_query(bbox)
    if args.print_query:
        print(query)
        return
    req = urllib.request.Request(
        OVERPASS_URL,
        data=query.encode("utf-8"),
        headers={"User-Agent": "mazzap-au-national/0.1", "Content-Type": "application/x-www-form-urlencoded"},
    )
    print(f"[osm] querying {OVERPASS_URL}", flush=True)
    with urllib.request.urlopen(req, timeout=120) as resp:
        osm = json.loads(resp.read().decode("utf-8"))
    split = _split_osm(osm)
    out_dir = os.path.join(data_dir, "sources", "osm")
    selected = [s.strip() for s in args.layers.split(",") if s.strip()]
    unknown = [s for s in selected if s not in split]
    if unknown:
        raise SystemExit(f"unknown OSM layer id(s): {', '.join(unknown)}")
    for layer_id in selected:
        features = split[layer_id]
        path = os.path.join(out_dir, layer_id + ".geojson")
        _write_geojson(path, features)
        print(f"[osm] {layer_id}: {len(features)} features -> {path}")
        if features and not args.no_add_layer:
            _run_add_layer_for_geojson(layer_id, path, data_dir)
            _copy_local_entity_file(layer_id, data_dir)
            if not args.no_store_entities:
                _register_entities(layer_id, data_dir)
    if not args.no_add_layer:
        _update_scene_entity_layers(data_dir)


def write_rain_presets(args):
    data_dir = os.path.abspath(args.data_dir)
    climate_dir = os.path.join(data_dir, "climate")
    os.makedirs(climate_dir, exist_ok=True)
    summary = {
        "source": "manual Australian rain presets",
        "n_full_water_years": 0,
        "storm_1day_mm_median": args.median_1day_mm,
        "storm_1day_mm_p90": args.p90_1day_mm,
        "storm_1day_mm_max": args.max_1day_mm,
        "storm_3day_mm_median": args.median_3day_mm,
        "storm_3day_mm_p90": args.p90_3day_mm,
        "storm_3day_mm_max": args.max_3day_mm,
        "note": ("Manual Australian rainfall presets for Mazzap rain scenarios. "
                 "Replace with BoM/AGCD/SILO-derived statistics when available. "
                 "Values are millimetres of total rainfall."),
    }
    path = os.path.join(climate_dir, "forcing-summary.json")
    with open(path, "w") as fh:
        json.dump(summary, fh, indent=2)
    print(f"wrote {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("catalog", help="print Australian source catalogue")
    c.add_argument("--json", action="store_true", help="machine-readable output")

    i = sub.add_parser("ingest-template", help="print an add-layer command for a downloaded source")
    i.add_argument("id", help="catalog layer id")
    i.add_argument("source", help="downloaded local source path")
    i.add_argument("--data-dir", default="./twins/au/data")

    sub.add_parser("tern-note", help="print current SLGA/TERN handling note")

    s = sub.add_parser("fetch-slga", help="fetch selected public SLGA WCS rasters and add them to a twin")
    area = s.add_mutually_exclusive_group(required=True)
    area.add_argument("--aoi", help="AOI polygon readable by GDAL/OGR")
    area.add_argument("--bbox", help="WGS84 minLon,minLat,maxLon,maxLat")
    s.add_argument("--data-dir", required=True, help="target twin data dir")
    s.add_argument("--layers", default="clay,sand,organic_carbon,available_water_capacity,depth_of_soil",
                   help="comma-separated keys; use tern-note to list available keys")
    s.add_argument("--print-urls", action="store_true", help="print WCS URLs without downloading")
    s.add_argument("--no-add-layer", action="store_true",
                   help="download GeoTIFFs only; do not run scripts/add_layer.py")

    o = sub.add_parser("fetch-osm", help="fetch OSM roads/buildings/water/landuse and add them to a twin")
    oarea = o.add_mutually_exclusive_group(required=True)
    oarea.add_argument("--aoi", help="AOI polygon readable by GDAL/OGR")
    oarea.add_argument("--bbox", help="WGS84 minLon,minLat,maxLon,maxLat")
    o.add_argument("--data-dir", required=True, help="target twin data dir")
    o.add_argument("--layers", default="osm_roads,osm_buildings,osm_waterways,osm_water,osm_landuse",
                   help="comma-separated OSM layer ids")
    o.add_argument("--print-query", action="store_true", help="print Overpass query without running it")
    o.add_argument("--no-add-layer", action="store_true",
                   help="download GeoJSON only; do not add viewer layers")
    o.add_argument("--no-store-entities", action="store_true",
                   help="do not register roads/buildings as store entities")

    r = sub.add_parser("write-rain-presets",
                       help="write manual Australian rainfall presets for the simulation UI")
    r.add_argument("--data-dir", required=True, help="target twin data dir")
    r.add_argument("--median-1day-mm", type=float, required=True)
    r.add_argument("--p90-1day-mm", type=float, required=True)
    r.add_argument("--max-1day-mm", type=float, required=True)
    r.add_argument("--median-3day-mm", type=float, default=None)
    r.add_argument("--p90-3day-mm", type=float, default=None)
    r.add_argument("--max-3day-mm", type=float, default=None)

    args = ap.parse_args()
    if args.cmd == "catalog":
        print_catalog(args.json)
    elif args.cmd == "ingest-template":
        print_ingest_template(args.id, args.source, args.data_dir)
    elif args.cmd == "tern-note":
        print_tern_note()
    elif args.cmd == "fetch-slga":
        fetch_slga(args)
    elif args.cmd == "fetch-osm":
        fetch_osm(args)
    elif args.cmd == "write-rain-presets":
        if args.median_3day_mm is None:
            args.median_3day_mm = args.median_1day_mm * 1.8
        if args.p90_3day_mm is None:
            args.p90_3day_mm = args.p90_1day_mm * 1.8
        if args.max_3day_mm is None:
            args.max_3day_mm = args.max_1day_mm * 1.8
        write_rain_presets(args)


if __name__ == "__main__":
    raise SystemExit(main())
