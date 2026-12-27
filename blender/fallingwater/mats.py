"""Materials of Fallingwater: ochre concrete, Pottsville sandstone, Cherokee red steel, waxed flagstone, forest floor."""
import bpy
from materials import NT, simple, wood, fabric, leaf, bark, gravel, glass

GREEN = [(0.0, (0.036, 0.085, 0.014)), (0.35, (0.072, 0.142, 0.020)), (0.62, (0.125, 0.200, 0.026)), (0.84, (0.165, 0.215, 0.030)), (0.95, (0.33, 0.26, 0.035)), (1.0, (0.42, 0.17, 0.025))]
RHODO = [(0.0, (0.018, 0.050, 0.014)), (0.6, (0.036, 0.085, 0.020)), (1.0, (0.075, 0.125, 0.028))]
FERN = [(0.0, (0.045, 0.105, 0.016)), (0.7, (0.095, 0.170, 0.026)), (1.0, (0.20, 0.21, 0.045))]
LITTER = [(0.0, (0.30, 0.17, 0.060)), (0.4, (0.20, 0.105, 0.045)), (0.75, (0.12, 0.070, 0.036)), (1.0, (0.34, 0.23, 0.10))]


def sandstone(name, island=True, lo=(0.150, 0.128, 0.100), mid=(0.275, 0.235, 0.175), hi=(0.40, 0.345, 0.250), rough=.88):
    t = NT(name)
    g = t.n('NewGeometry'); p = g.outputs['Position']
    r = t.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac'] if island else t.noise(t.vmath('MULTIPLY', p, (.6, .6, 9)), 1.0, 2)
    n = t.noise(t.vmath('MULTIPLY', p, (1.6, 1.6, 9)), 2.0, 6, .62)
    fine = t.noise(p, 34, 5, .7)
    col = t.ramp(t.math('ADD', t.math('MULTIPLY', r, .62), t.math('MULTIPLY', n, .40)), [(.12, lo), (.45, mid), (.82, hi)])
    rust = t.ramp(t.noise(p, 1.7, 5, .6), [(.52, 0.), (.72, .55)])
    col = t.mix(rust, col, (.27, .165, .085))
    col = t.mix(t.math('MULTIPLY', fine, .55), col, (.10, .085, .066))
    m = t.pbr(Base_Color=col, Roughness=rough, Specular_IOR_Level=.25, Normal=t.bump(t.math('ADD', t.math('MULTIPLY', fine, .6), n), .55, .014))
    m.diffuse_color = (*mid, 1)
    return m


def concrete():
    t = NT('Ochre concrete')
    p = t.n('NewGeometry').outputs['Position']
    big = t.noise(p, .55, 5, .6)
    streak = t.noise(t.vmath('MULTIPLY', p, (3.5, 3.5, .35)), 1.2, 5, .62)
    col = t.mix(big, (.62, .465, .280), (.70, .54, .340))
    col = t.mix(t.ramp(streak, [(.55, 0.), (.85, .30)]), col, (.40, .30, .20))
    fine = t.noise(p, 55, 4, .6)
    m = t.pbr(Base_Color=col, Roughness=.78, Specular_IOR_Level=.3, Normal=t.bump(fine, .10, .003))
    m.diffuse_color = (.66, .5, .32, 1)
    return m


def flagstone():
    t = NT('Waxed flagstone')
    p = t.n('NewGeometry').outputs['Position']
    w = t.vmath('ADD', p, t.vmath('MULTIPLY', t.n('TexNoise', Vector=p, Scale=1.3, Detail=3.0).outputs[1], (.55, .55, 0)))
    kw = dict(Vector=w, Scale=1.45, Randomness=.95)
    e = t.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE', 'voronoi_dimensions': '2D'}, **kw).outputs[0]
    c = t.n('TexVoronoi', {'feature': 'F1', 'voronoi_dimensions': '2D'}, **kw).outputs['Color']
    r = t.n('SeparateColor', Color=c).outputs[0]
    n = t.noise(p, 5, 7, .65)
    col = t.ramp(t.math('ADD', t.math('MULTIPLY', r, .55), t.math('MULTIPLY', n, .45)), [(.2, (.085, .072, .056)), (.5, (.165, .140, .105)), (.8, (.255, .215, .155))])
    j = t.ramp(e, [(.012, 1.), (.030, 0.)])
    col = t.mix(j, col, (.085, .072, .058))
    h = t.math('SUBTRACT', t.math('MULTIPLY', n, .5), j)
    m = t.pbr(Base_Color=col, Roughness=t.math('ADD', .20, t.math('ADD', t.math('MULTIPLY', n, .22), t.math('MULTIPLY', j, .4))), Normal=t.bump(h, .35, .008))
    m.diffuse_color = (.17, .145, .11, 1)
    return m


def forest_floor():
    t = NT('Forest floor')
    g = t.n('NewGeometry'); p = g.outputs['Position']
    big, fine = t.noise(p, .22, 5), t.noise(p, 11, 7, .72)
    nz = t.n('SeparateXYZ', Vector=g.outputs['Normal']).outputs[2]
    soil = t.mix(fine, (.055, .036, .022), (.20, .130, .070))
    moss = t.mix(fine, (.022, .040, .008), (.075, .105, .020))
    col = t.mix(t.ramp(big, [(.47, 0.), (.62, .85)]), soil, moss)
    st = t.noise(t.vmath('MULTIPLY', p, (1, 1, 2.6)), 1.9, 9, .70)
    rock = t.ramp(st, [(.3, (.055, .050, .040)), (.52, (.18, .162, .126)), (.72, (.32, .285, .215))])
    rock = t.mix(t.math('MULTIPLY', t.ramp(t.noise(p, .9, 6, .65), [(.50, 0.), (.60, 1.)]), .75), rock, t.mix(fine, (.024, .042, .008), (.085, .115, .022)))
    wet = t.n('Attribute', {'attribute_name': 'wet'}).outputs['Fac']
    k = t.math('MAXIMUM', t.ramp(nz, [(.62, 1.), (.82, 0.)]), wet)
    col = t.mix(k, col, rock)
    col = t.mix(t.math('MULTIPLY', wet, .55), col, (.030, .027, .020))
    return t.pbr(Base_Color=col, Roughness=t.math('SUBTRACT', .95, t.math('MULTIPLY', wet, .55)), Specular_IOR_Level=.3, Normal=t.bump(t.math('ADD', fine, st), .7, .04))


def boulder():
    t = NT('Boulder')
    g = t.n('NewGeometry'); p = g.outputs['Position']; s = t.n('SeparateXYZ', Vector=g.outputs['Normal']).outputs[2]
    st = t.noise(t.vmath('MULTIPLY', p, (1, 1, 2.8)), 1.7, 9, .69); fine = t.noise(p, 16, 7, .7)
    col = t.ramp(st, [(.28, (.070, .062, .050)), (.5, (.215, .190, .148)), (.75, (.36, .32, .245))])
    col = t.mix(t.math('MULTIPLY', fine, .55), col, (.08, .07, .055))
    moss = t.math('MULTIPLY', t.ramp(t.noise(p, .8, 5, .65), [(.50, 0.), (.62, 1.)]), t.ramp(s, [(.35, 0.), (.8, .85)]))
    col = t.mix(moss, col, t.mix(fine, (.024, .042, .008), (.085, .115, .022)))
    z = t.n('SeparateXYZ', Vector=p).outputs[2]
    wet = t.n('Attribute', {'attribute_name': 'wet'}).outputs['Fac']
    col = t.mix(t.math('MULTIPLY', wet, .72), col, (.022, .020, .015))
    return t.pbr(Base_Color=col, Roughness=t.math('SUBTRACT', .92, t.math('MULTIPLY', wet, .62)), Specular_IOR_Level=.35, Normal=t.bump(t.math('ADD', t.math('ADD', fine, t.math('MULTIPLY', st, 1.8)), t.math('MULTIPLY', t.ramp(t.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Vector=t.vmath('MULTIPLY', p, (1, 1, 2.2)), Scale=1.1).outputs[0], [(0., 0.), (.05, 1.)]), .8)), 1.0, .05))


def stream():
    t = NT('Bear Run')
    p = t.n('NewGeometry').outputs['Position']
    h = t.math('ADD', t.noise(t.vmath('MULTIPLY', p, (.9, 1.5, 1)), 1.6, 5, .6), t.math('MULTIPLY', t.noise(p, 9, 3), .15))
    return t.pbr(Base_Color=(.030, .032, .018), Roughness=.05, IOR=1.33, Normal=t.bump(h, .22, .05))


def falling():
    """Falling water: white strands with gaps."""
    t = NT('Falling water')
    uv = t.n('UVMap').outputs[0]
    s = t.noise(t.vmath('MULTIPLY', uv, (9, .55, 1)), 1.6, 6, .68, .25)
    a = t.ramp(s, [(.40, .0), (.52, .45), (.68, .95)])
    ed = t.n('SeparateXYZ', Vector=uv).outputs
    d = t.n('BsdfDiffuse', Color=(.80, .86, .88)); tr = t.n('BsdfTranslucent', Color=(.80, .87, .90))
    w = t.n('MixShader', i0=.45); t.set(w, 'i1', d); t.set(w, 'i2', tr)
    fade = t.n('Attribute', {'attribute_name': 'fade'}).outputs['Fac']
    mx = t.n('MixShader', i0=t.math('MULTIPLY', a, fade)); t.set(mx, 'i1', t.n('BsdfTransparent')); t.set(mx, 'i2', w)
    return t.surface(mx)


def foam():
    t = NT('Foam')
    p = t.n('NewGeometry').outputs['Position']
    n = t.noise(p, 3.4, 8, .72, .6)
    fade = t.n('Attribute', {'attribute_name': 'fade'}).outputs['Fac']
    a = t.math('MULTIPLY', t.ramp(t.math('ADD', n, t.math('MULTIPLY', fade, .25)), [(.55, 0.), (.72, .9)]), fade)
    mx = t.n('MixShader', i0=a); t.set(mx, 'i1', t.n('BsdfTransparent')); t.set(mx, 'i2', t.n('BsdfDiffuse', Color=(.78, .83, .84)))
    return t.surface(mx)


def emission(name, col, e, base=(.8, .7, .5)):
    t = NT(name)
    return t.pbr(Base_Color=base, Roughness=.6, Emission_Color=col, Emission_Strength=e)


def build():
    return dict(
        stone=sandstone('Sandstone'), stone_flat=sandstone('Sandstone courses', False), mortar=simple('Mortar', (.085, .072, .058), .95), concrete=concrete(), flag=flagstone(),
        red=simple('Cherokee red steel', (.175, .024, .016), .42), plaster=simple('Plaster', (.68, .56, .41), .85), cork=simple('Cork', (.34, .21, .115), .7), glass=glass(),
        walnut=wood('Black walnut', (.27, .135, .065), (.175, .080, .038), (.090, .040, .020), (.7, 9, 9)),
        linen=fabric('Cream wool', (.70, .62, .47), 700), red_wool=fabric('Red wool', (.42, .045, .022), 700), gold_wool=fabric('Gold wool', (.62, .36, .07), 700),
        kettle=simple('Red enamel', (.33, .022, .014), .22), soot=simple('Soot', (.018, .016, .014), .95), iron=simple('Wrought iron', (.03, .028, .027), .5, .7), books=simple('Books', (.23, .10, .055), .8),
        coffer=emission('Coffer panel', (1., .74, .42), .8), ceramic=simple('Ceramic', (.62, .55, .42), .15), soil=simple('Soil', (.05, .034, .022), .95), gravel=gravel(), bark=bark(),
        leaf=leaf('Summer leaves', GREEN, .5), rhodo=leaf('Rhododendron', RHODO, .22), fern=leaf('Fern', FERN, .4, False), litter=leaf('Leaf litter', LITTER, .1, False),
        ground=forest_floor(), rock=boulder(), water=stream(), fall=falling(), foam=foam())
