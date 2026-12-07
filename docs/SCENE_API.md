# Writing a scene

Copy `examples/ring/scene.py` (simple) or `examples/chronograph/scene.py` (complex) and change it.

## Conventions

* **1 unit = 1 mm.** Model at real size.
* The product's **face points to +Z** (dial, stone, screen, lid). The most interesting **side detail points to +X**.
* Everything is parented to one `fk.root(...)`. Layer objects should be its direct children, or empties that group parts
  (see the chronograph's `MOVEMENT`).
* Original designs only: no brand names, logos or trademarked shapes.

## Skeleton

```python
import facetkit as fk

SCENE = dict(title='Thing', prompt='what the user asked for (typed in the terminal edit)')

def build():
    root = fk.root('THING')
    # ... geometry ...
    return fk.Product(root, radius=30, layers=[...], detach=[...], stats={...})
```

## Product

`fk.Product(root, radius, layers, detach=(), poses=None, macro=None, stats=None, min_gap=1.0, center=None)`

| Arg | Meaning |
|---|---|
| `radius` | Half the visible width in mm. Drives framing and lighting |
| `layers` | `[fk.Layer(name, objects, offset_mm)]`, outside-in. `+` lifts, `−` drops. Up to 14 |
| `detach` | `[fk.Detach(name, objects, (dx, dy, dz))]`: parts that leave the frame first |
| `poses` | Euler degrees per shot: `hero`, `macro`, `side`, `explode`. Defaults suit "face up" products |
| `macro` | `dict(cam0=, tgt0=, cam1=, tgt1=)` in world mm (macro pose applied): aim the glide at your best detail |
| `stats` | Numbers to brag about in the terminal edit, e.g. `{'pavé stones': 659}` |
| `min_gap` | Clearance required between exploded layers |
| `center` | Orbit centre in product space. Default: centre of the assembled bounds |

`fk.Layer(name, [obj, (obj, own_offset), ...], offset)`: pairs let parts inside one layer travel slightly differently
(stacked watch hands).

## Kit

**Geometry**: `root`, `revolve(name, [(r, z)...], mat)`, `box`, `cylinder`, `sphere`, `extrude_outline(name, [(x, y)...], z0, z1, mat)`,
`instance(mesh, name, loc, rotz | rot=(x, y, z))`, `text(body, loc, size, mat, font)`, `import_glb(path, keep, remap, parent)`,
`from_bmesh`, `local_bbox(objs, ref)`.

**Gems**: `brilliant(r)`, `baguette(w_in, w_out, length)`, `ring_of_baguettes(n, r_in, r_out, z, parent)`,
`ring_of_brilliants(n, radius, r_stone, z, parent)`, `pave_hex(inside(x, y), pitch, r_stone, z, parent, metal=...)`.

**Materials**: `diamond()`, `sapphire(color)`, `ruby()`, `emerald()`, `metal(kind, rough)` with kinds `white_gold, platinum,
steel, titanium, yellow_gold, rose_gold, black_pvd, copper`, `brushed(kind)`, `blued_steel()`, `sapphire_crystal()`, `glass()`,
`lacquer(color)`, `plastic(color)`, `rubber()`, `ceramic()`, `emissive(color, strength)`, `leather_croc(dark, light)`,
`principled(...)` for anything else.

## Checklist before rendering

1. `facet check scene.py` is green (no layer collisions).
2. `facet still scene.py --at hero` and `--at macro`: the product is framed and the macro hits the detail.
3. `facet still scene.py --at explode`: every layer is visible and readable.
4. `facet preview scene.py`: motion feels right.
5. `facet estimate scene.py --price ...`, then `facet render`.

## Typical layer recipes

| Product | Layers (outside-in) |
|---|---|
| Watch | crystal +62, bezel stones +52, bezel +44, hands +37, markers +26, pavé +18, dial +9 · caseback −52, movement −24 |
| Ring | centre stone +34, claws +26, halo stones +19, halo setting +12, basket +6 |
| Headphones cup | cushion +40, grille +30, driver +20, board +10 · shell −20 |
| Perfume | cap +60, collar +40, atomiser +25 · glass body 0 |
| Sneaker | laces +60, upper +40, insole +25 · midsole −20, outsole −40 |
