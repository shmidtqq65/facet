"""FACET kit: build a product in code, get a path-traced product film.

    import facetkit as fk
    def build():
        root = fk.root('THING')
        ...
        return fk.Product(root, radius=24, layers=[fk.Layer('lid', [lid], 30)])
"""
from .geo import root, revolve, box, cylinder, sphere, extrude_outline, instance, text, import_glb, local_bbox, from_bmesh
from .gems import brilliant, baguette, ring_of_baguettes, ring_of_brilliants, pave_hex, stone_depth
from .product import Product, Layer, Detach
from . import materials, studio, geo, gems
from .materials import (principled, diamond, sapphire, ruby, emerald, metal, brushed, blued_steel, sapphire_crystal,
                        glass, lacquer, plastic, rubber, ceramic, emissive, leather_croc)
import os as _os
ASSETS = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'assets')
FONT_SERIF = _os.path.join(ASSETS, 'fonts', 'DejaVuSerif-Bold.ttf')
__version__ = '1.0.0'
