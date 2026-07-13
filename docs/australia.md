# Australian Pack

`packs/au-national` is the Australian adaptation layer. It keeps Australian
dataset names, labels, styling and conservative vegetation assumptions out of
the region-agnostic engine.

The first working path is intentionally practical:

1. Build terrain from any Australian DEM.
2. Add imagery from DEA, state, drone or licensed GeoTIFFs.
3. Add downloaded or exported Australian layers through `add-layer`.
4. Run the viewer with `TWIN_PACK=au-national`.

```bash
npm run ingest-dem -- dem.tif --aoi farm_boundary.geojson \
  --data-dir ./twins/farm/data --name "Australian farm"

npm run ingest-imagery -- orthophoto.tif --data-dir ./twins/farm/data

TWIN_PACK=au-national npm run add-layer -- clum.gpkg \
  --id abares_clum --label "ABARES land use" \
  --data-dir ./twins/farm/data

printf "au-national\n" > ./twins/farm/data/pack.txt
TWIN_DATA_DIR=./twins/farm/data PORT=4174 npm start
```

## Source Catalogue

List the Australian source catalogue:

```bash
npm run fetch-au-layers -- catalog
npm run fetch-au-layers -- catalog --json
```

Generate an `add-layer` command shape for a downloaded source:

```bash
npm run fetch-au-layers -- ingest-template abares_clum ./downloads/clum.gpkg \
  --data-dir ./twins/farm/data
```

## Roads, Buildings and Water From OSM

OpenStreetMap is the quickest public context source for roads, tracks, building
footprints, mapped waterways, water bodies and broad land-use polygons:

```bash
npm run fetch-au-layers -- fetch-osm \
  --aoi farm_boundary.geojson \
  --data-dir ./twins/farm/data
```

This writes raw source files under `sources/osm/`, registers viewer atlas layers
such as `osm_roads` and `osm_buildings`, and registers roads/buildings as store
entities where possible. Coverage depends on what has been mapped in OSM.

## Hydrology Baseline and Rain

After terrain is ingested, run the terrain hydrology baseline once:

```bash
npm run analyze-hydrology -- --data-dir ./twins/farm/data
```

Then run an explicit rain scenario:

```bash
npm run hydro-scenario -- --data-dir ./twins/farm/data \
  --mode rain --rain-in 2.0 --storm-hours 12
```

Until a BoM/AGCD/SILO fetcher is wired, you can seed rain presets manually from
local design-rainfall or farm records:

```bash
npm run fetch-au-layers -- write-rain-presets \
  --data-dir ./twins/farm/data \
  --median-1day-mm 35 --p90-1day-mm 80 --max-1day-mm 130
```

## Priority Sources

- Digital Earth Australia: Sentinel/Landsat analysis-ready data, land cover,
  fractional cover, water observations, hotspots and fuel moisture.
- Soil and Landscape Grid of Australia / TERN: soil and landscape attributes.
- ABARES ACLUMP / CLUM: national and catchment-scale land use and commodities.
- Bureau of Meteorology Geofabric: flowlines, water bodies, catchments,
  aquifers and monitoring points.
- DCCEEW NVIS and IBRA: vegetation communities and bioregional context.
- State/territory portals: aerial imagery, cadastre, water assets, native
  vegetation, planning constraints and local environment layers.
- Farm-owned data: paddocks, soil tests, crop history, yield maps, irrigation
  infrastructure, sensor locations and drone imagery.

## TERN / SLGA

TERN GeoServer exposes useful SLGA rasters publicly through WCS, including clay,
sand, silt, organic carbon, available water capacity, bulk density, depth of
soil, drained upper limit, 15 bar lower limit and cation exchange capacity.

```bash
npm run fetch-au-layers -- fetch-slga --aoi farm_boundary.geojson \
  --data-dir ./twins/farm/data \
  --layers clay,sand,organic_carbon,available_water_capacity,depth_of_soil
```

Use `--bbox minLon,minLat,maxLon,maxLat` instead of `--aoi` when you only need
a quick rectangular clip. Use `--print-urls` to inspect the WCS requests without
downloading.

Some TERN products may still need account/API access or manual download. If you
get a TERN data key, keep it in:

```bash
export TERN_DATA_API_KEY=...
```

Then use:

```bash
npm run fetch-au-layers -- tern-note
```

For products not published through GeoServer WCS, download COG/API outputs for
the AOI and ingest them as GeoTIFFs with stable ids such as `slga_ph`.

## Data Reality

Australia has strong national contextual datasets, but public high-resolution
farm-scale aerial imagery is not as uniform as the US NAIP path. Use DEA for a
national baseline and bring state, council, drone or licensed imagery when the
twin needs inspection-grade detail.
