"""What a scene hands to the film engine."""


class Layer:
    """A group of parts that flies away together during the teardown.

    offset: millimetres along the product's local Z. Positive = lifts up (crystal,
    bezel, hands...), negative = drops down (caseback, movement...).
    objects: list of objects, or (object, own_offset) pairs for parts inside one
    layer that need slightly different travel (e.g. stacked hands).
    List layers OUTSIDE-IN: the part you would remove first comes first.
    """

    def __init__(self, name, objects, offset):
        self.name = name
        self.offset = float(offset)
        self.items = [(o, float(offset)) if not isinstance(o, tuple) else (o[0], float(o[1])) for o in objects]

    @property
    def objects(self):
        return [o for o, _ in self.items]


class Detach:
    """Parts that slide out of frame before the teardown (straps, cables, stands).
    move: (x, y, z) travel in product-local millimetres."""

    def __init__(self, name, objects, move):
        self.name = name
        self.objects = list(objects)
        self.move = tuple(move)


class Product:
    def __init__(self, root, radius, layers, detach=(), poses=None, macro=None, stats=None, min_gap=1.0, center=None):
        """
        root    : empty that every part is parented to
        radius  : characteristic radius in mm (half the visible width of the assembled product)
        layers  : [Layer, ...] outside-in
        detach  : [Detach, ...]
        poses   : optional dict of euler degrees for 'hero', 'macro', 'side', 'explode'
        macro   : optional dict cam0/tgt0/cam1/tgt1 (product-local mm) for the macro glide
        stats   : dict of numbers worth bragging about, shown in the terminal cut
        min_gap : required clearance (mm) between neighbouring layers when fully exploded
        center  : product-local point the camera orbits; default = centre of the assembled bounds
        """
        self.root = root
        self.radius = float(radius)
        self.layers = list(layers)
        self.detach = list(detach)
        self.poses = poses or {}
        self.macro = macro
        self.stats = stats or {}
        self.min_gap = min_gap
        self.center = center
