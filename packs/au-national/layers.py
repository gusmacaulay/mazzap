"""Australian national layer labels, styling and light enrichment."""

import math


label_keys = (
    "__label", "label", "name", "NAME", "Name", "TITLE", "title",
    "ALUM_DESC", "PRIMARY_V7", "LU_DESC", "NVIS_NAME", "MVG_NAME",
    "MVS_NAME", "IBRA_REG_NAME", "SUB_NAME_7", "AHGFName",
    "HYDRO_NAME", "FEATURE_NAME", "SITE_NAME", "id",
)


VECTOR_STYLES = {
    "abares_clum": ("ABARES land use", "rgba(198,166,74,0.36)", "#8f6d19", "polygon", True),
    "abares_commodities": ("ABARES commodities", "rgba(212,132,52,0.34)", "#9a5523", "polygon", True),
    "nvis": ("NVIS native vegetation", "rgba(64,142,81,0.34)", "#2d7a45", "polygon", True),
    "nvis_extant": ("NVIS extant vegetation", "rgba(64,142,81,0.34)", "#2d7a45", "polygon", True),
    "nvis_pre1750": ("NVIS pre-1750 vegetation", "rgba(113,159,72,0.28)", "#5f893c", "polygon", True),
    "ibra_regions": ("IBRA regions", "rgba(120,118,181,0.22)", "#6866a8", "polygon", True),
    "ibra_subregions": ("IBRA subregions", "rgba(145,139,202,0.20)", "#716bb4", "polygon", True),
    "capad": ("Protected areas (CAPAD)", "rgba(63,133,171,0.28)", "#2c769d", "polygon", True),
    "geofabric_flowlines": ("Geofabric flowlines", "rgba(0,0,0,0)", "#2a80b9", "line"),
    "geofabric_waterbodies": ("Geofabric water bodies", "rgba(63,153,191,0.32)", "#267ca2", "polygon"),
    "geofabric_catchments": ("Geofabric catchments", "rgba(83,150,170,0.16)", "#5d94a7", "polygon", True),
    "bom_monitoring_sites": ("BoM monitoring sites", "rgba(0,0,0,0)", "#0c6a8f", "point"),
    "state_cadastre": ("Cadastre", "rgba(0,0,0,0)", "#6b6b6b", "polygon"),
    "paddocks": ("Paddocks", "rgba(236,190,70,0.22)", "#bf8a1f", "polygon", True),
    "irrigation_assets": ("Irrigation assets", "rgba(0,0,0,0)", "#007c89", "line"),
    "osm_roads": ("OSM roads", "rgba(0,0,0,0)", "#575757", "line"),
    "osm_buildings": ("OSM buildings", "rgba(132,116,98,0.42)", "#6f6253", "polygon"),
    "osm_waterways": ("OSM waterways", "rgba(0,0,0,0)", "#2786b5", "line"),
    "osm_water": ("OSM water", "rgba(56,145,188,0.34)", "#247da3", "polygon"),
    "osm_landuse": ("OSM land use", "rgba(139,165,92,0.22)", "#6f8d48", "polygon", True),
}


RASTER_LABELS = {
    "dea_land_cover": "DEA Land Cover",
    "dea_fractional_cover_pv": "DEA Fractional Cover - photosynthetic vegetation",
    "dea_fractional_cover_npv": "DEA Fractional Cover - non-photosynthetic vegetation",
    "dea_fractional_cover_bs": "DEA Fractional Cover - bare soil",
    "dea_water_observations": "DEA Water Observations",
    "dea_water_observations_stats": "DEA Water Observations Statistics",
    "dea_hotspots": "DEA Hotspots",
    "dea_fuel_moisture": "DEA Fuel Moisture",
    "slga_ph": "SLGA soil pH",
    "slga_clay": "SLGA clay",
    "slga_sand": "SLGA sand",
    "slga_silt": "SLGA silt",
    "slga_organic_carbon": "SLGA organic carbon",
    "slga_available_water_capacity": "SLGA available water capacity",
    "slga_bulk_density": "SLGA bulk density",
    "slga_depth_of_soil": "SLGA depth of soil",
    "slga_drained_upper_limit": "SLGA drained upper limit",
    "slga_lower_limit_15bar": "SLGA 15 bar lower limit",
    "slga_cation_exchange_capacity": "SLGA cation exchange capacity",
    "slga_slope": "SLGA slope",
    "abares_clum_raster": "ABARES CLUM land use",
}


def _norm(value):
    return str(value or "").strip()


def enrich(layer_name, props):
    """Add stable, readable labels from common Australian source attributes."""
    name = layer_name.lower()
    if "abares" in name or "clum" in name:
        alum = _norm(props.get("ALUM_DESC") or props.get("PRIMARY_V7") or props.get("LU_DESC"))
        commodity = _norm(props.get("COMMODITY") or props.get("Commodity") or props.get("commodity"))
        if alum and commodity:
            props.setdefault("__label", f"{alum} - {commodity}")
        elif alum:
            props.setdefault("__label", alum)
    elif "nvis" in name:
        mvg = _norm(props.get("MVG_NAME") or props.get("MVG") or props.get("MAJOR_VEG"))
        mvs = _norm(props.get("MVS_NAME") or props.get("MVS"))
        if mvg and mvs:
            props.setdefault("__label", f"{mvg} - {mvs}")
        elif mvg:
            props.setdefault("__label", mvg)
    elif "ibra" in name:
        region = _norm(props.get("IBRA_REG_NAME") or props.get("REG_NAME_7") or props.get("REG_NAME"))
        sub = _norm(props.get("SUB_NAME_7") or props.get("SUB_NAME"))
        if region and sub:
            props.setdefault("__label", f"{region} - {sub}")
        elif region:
            props.setdefault("__label", region)
    elif "geofabric" in name:
        props.setdefault("__label", _norm(props.get("AHGFName") or props.get("HYDRO_NAME")
                                          or props.get("FEATURE_NAME")))


def vector_style(name):
    key = name.lower()
    if key in VECTOR_STYLES:
        return VECTOR_STYLES[key]
    if key.startswith("slga_"):
        return (RASTER_LABELS.get(key, name.replace("_", " ").title()),
                "rgba(153,112,80,0.30)", "#876246", "polygon", True)
    if key.startswith("dea_"):
        return (RASTER_LABELS.get(key, name.replace("_", " ").title()),
                "rgba(85,139,120,0.24)", "#3f7f6c", "polygon", True)
    return None


def raster_label(name):
    return RASTER_LABELS.get(name.lower())


def _ramp(arr, nodata, stops):
    import numpy as np

    finite = np.isfinite(arr)
    if nodata is not None and np.isfinite(nodata):
        finite &= arr != nodata
    vals = arr[finite]
    lo, hi = (float(vals.min()), float(vals.max())) if vals.size else (0.0, 1.0)
    span = (hi - lo) or 1.0
    rgba = np.zeros((arr.shape[0], arr.shape[1], 4), dtype=np.uint8)
    norm = np.clip((np.nan_to_num(arr, nan=lo) - lo) / span, 0, 1)
    stop_count = len(stops) - 1
    for row in range(arr.shape[0]):
        for col in range(arr.shape[1]):
            if not finite[row, col]:
                continue
            x = min(0.999, float(norm[row, col])) * stop_count
            i = int(math.floor(x))
            t = x - i
            a, b = stops[i], stops[i + 1]
            rgba[row, col] = [int(a[c] + (b[c] - a[c]) * t) for c in range(3)] + [205]
    legend = {
        "min": {"name": "%.3g" % lo, "color": list(stops[0])},
        "max": {"name": "%.3g" % hi, "color": list(stops[-1])},
    }
    return rgba, legend


def render_raster(name, arr, nodata, helpers):
    key = name.lower()
    if key.startswith("slga_"):
        return _ramp(arr, nodata, [
            (69, 83, 92), (118, 112, 76), (172, 144, 85),
            (219, 189, 116), (238, 225, 178),
        ])
    if key.startswith("dea_fractional_cover"):
        return _ramp(arr, nodata, [
            (74, 88, 77), (96, 136, 89), (143, 174, 92),
            (205, 200, 111), (236, 223, 151),
        ])
    if key == "dea_fuel_moisture":
        return _ramp(arr, nodata, [
            (148, 61, 47), (206, 118, 61), (222, 186, 103),
            (120, 170, 127), (58, 126, 150),
        ])
    return None


class AustralianLayers:
    label_keys = label_keys

    def enrich(self, layer_name, props):
        return enrich(layer_name, props)

    def vector_style(self, name):
        return vector_style(name)

    def raster_label(self, name):
        return raster_label(name)

    def render_raster(self, name, arr, nodata, helpers):
        return render_raster(name, arr, nodata, helpers)


def load(context):
    return AustralianLayers()
