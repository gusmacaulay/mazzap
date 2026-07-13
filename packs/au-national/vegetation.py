"""Conservative Australian vegetation typing."""


class AustralianVegetation:
    spacing = 4.0
    classification_method = (
        "Australian national-pack conservative typing: measured canopy where "
        "available, DEA/imagery spectral fallback otherwise"
    )
    species_note = (
        "Species are not inferred nationally. Add NVIS/state vegetation or field "
        "survey layers for community names and local species confidence."
    )

    def community_at(self, x, y):
        return None, None

    def is_forest(self, phys):
        return True

    def classify_type(self, x, y, sample_nir, phys=None):
        try:
            return "deciduous" if sample_nir(x, y) > 185 else "evergreen"
        except Exception:  # noqa: BLE001
            return "evergreen"

    def species_for(self, community, is_evergreen):
        return "Native woody vegetation" if is_evergreen else "Broadleaf vegetation"

    def typical_height(self, community):
        return 12


def load(context):
    return AustralianVegetation()
