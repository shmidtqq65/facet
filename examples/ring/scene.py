"""Halo engagement ring: 6 mm round brilliant, 18-stone halo, four claws,
rose gold shank with pavé shoulders. Units: mm, stone faces +Z."""
import math
import facetkit as fk

SCENE = dict(
    title='Halo Ring',
    prompt='design an original halo engagement ring: 6 mm brilliant, rose gold, pavé shoulders. path-traced teardown film.',
)


def build():
    ROSE = fk.metal('rose_gold', 0.06)
    PLAT = fk.metal('platinum', 0.05)
    DIA = fk.diamond()
    R = fk.root('RING')

    # shank: lathe around Z, then stand it up so the finger axis is Y
    band = fk.revolve('shank', [(8.6, -1.0), (8.8, -1.1), (10.0, -1.1), (10.4, -0.6), (10.5, 0.0),
                                (10.4, 0.6), (10.0, 1.1), (8.8, 1.1), (8.6, 1.0)], ROSE, parent=R)
    band.rotation_euler = (math.pi / 2, 0, 0)

    # pavé shoulders following the top of the band
    sh = fk.brilliant(0.38, DIA)
    shoulders = []
    for side in (1, -1):
        for i in range(10):
            th = math.radians(16 + i * 4.6) * side
            shoulders.append(fk.instance(sh, f'shoulder{len(shoulders):02d}', (10.55 * math.sin(th), 0, 10.55 * math.cos(th)),
                                         rot=(0, th, 0), parent=R))

    # basket / gallery under the head
    basket = fk.revolve('basket', [(1.2, 9.9), (2.7, 9.9), (3.1, 11.0), (2.9, 11.5), (1.6, 11.5), (1.2, 10.8)], PLAT, parent=R)
    # halo setting + halo stones
    halo_set = fk.revolve('halo_setting', [(3.25, 11.65), (4.55, 11.65), (4.65, 12.25), (4.45, 12.55), (4.3, 12.4),
                                           (3.4, 12.4), (3.25, 12.55), (3.1, 12.25)], PLAT, parent=R)
    halo = fk.ring_of_brilliants(18, 3.88, 0.42, 12.78, R, DIA)
    # four claws
    claws = []
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c = fk.cylinder(f'claw{i}', 0.32, 4.4, (2.95 * math.cos(a), 2.95 * math.sin(a), 13.0), PLAT, segments=24,
                        rot=(math.sin(a) * 0.12, -math.cos(a) * 0.12, 0), parent=R)
        tip = fk.sphere(f'claw{i}_tip', 0.36, (0, 0, 2.2), PLAT, subdiv=2, parent=c)
        claws.append(c)
    # centre stone, girdle just above the claws' seat
    centre = fk.instance(fk.brilliant(3.0, DIA), 'centre_stone', (0, 0, 14.3), 0.2, parent=R)

    layers = [
        fk.Layer('centre stone', [centre], 34),
        fk.Layer('claws', claws, 26),
        fk.Layer('halo stones', halo, 19),
        fk.Layer('halo setting', [halo_set], 12),
        fk.Layer('basket', [basket], 6),
    ]
    return fk.Product(R, radius=14, layers=layers,
                      macro=dict(cam0=(14, -20, 30), tgt0=(3, 0, 13.4), cam1=(-2, -24, 29), tgt1=(-3, 1, 13.4)),
                      stats={'centre stone': '6.0 mm', 'halo stones': len(halo), 'shoulder pavé': len(shoulders)},
                      min_gap=1.0)
