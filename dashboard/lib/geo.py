"""Approximate town-centre coordinates used to place the (simulated) beaches on the map."""
import pandas as pd

TOWNS = {
    "La Marsa": (36.885, 10.330), "Carthage": (36.853, 10.340), "La Goulette": (36.815, 10.310),
    "Raoued": (36.945, 10.190), "Ennasr": (36.862, 10.165), "Rades": (36.770, 10.285),
    "Hammam Lif": (36.730, 10.340), "Hammamet": (36.400, 10.615), "Kelibia": (36.847, 11.095),
    "Korba": (36.578, 10.860), "Bizerte": (37.275, 9.875), "Ghar El Melh": (37.168, 10.195),
    "Sousse": (35.830, 10.640), "Hammam Sousse": (35.862, 10.605), "Monastir": (35.775, 10.828),
    "Skanes": (35.766, 10.765), "Mahdia": (35.505, 11.065), "Chebba": (35.237, 11.115),
    "Sfax": (34.735, 10.765), "Mahres": (34.528, 10.500), "Gabes": (33.885, 10.115),
    "Mareth": (33.640, 10.300), "Djerba": (33.875, 10.995), "Zarzis": (33.505, 11.115),
}


def locate(df):
    """Add lat / lon. The two beaches of a town are shifted slightly so both dots stay visible."""
    pos = []
    for beach, town in zip(df["beach"], df["municipality"]):
        lat, lon = TOWNS.get(town, (None, None))
        if lat is not None and beach.endswith("2"):
            lat, lon = lat - 0.030, lon + 0.040
        pos.append((lat, lon))
    return df.assign(lat=[p[0] for p in pos], lon=[p[1] for p in pos])
