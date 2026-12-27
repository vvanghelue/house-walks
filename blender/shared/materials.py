"""Procedural materials (no image files)."""
import bpy


class NT:
    def __init__(self, name):
        self.m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.n('OutputMaterial')

    def n(self, typ, attrs=None, **inp):
        nd = self.t.nodes.new('ShaderNode' + typ)
        for k, v in (attrs or {}).items():
            setattr(nd, k, v)
        for k, v in inp.items():
            self.set(nd, k.replace('_', ' '), v)
        return nd

    def set(self, nd, key, v):
        s = nd.inputs[int(key[1:])] if key[0] == 'i' and key[1:].isdigit() else nd.inputs[key]
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(v.outputs[0], s)
        else:
            s.default_value = (*v, 1) if s.type == 'RGBA' and len(v) == 3 else v

    def math(self, op, a, b=0.0, clamp=False):
        return self.n('Math', {'operation': op, 'use_clamp': clamp}, i0=a, i1=b).outputs[0]

    def vmath(self, op, a, b):
        return self.n('VectorMath', {'operation': op}, i0=a, i1=b).outputs[0]

    def mix(self, fac, a, b, mode='MIX'):
        nd = self.n('Mix', {'data_type': 'RGBA', 'blend_type': mode})
        self.set(nd, 'i0', fac); self.set(nd, 'i6', a); self.set(nd, 'i7', b)
        return nd.outputs[2]

    def ramp(self, fac, stops):
        nd = self.n('ValToRGB', Fac=fac)
        e = nd.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, col) in zip(e, stops):
            el.position, el.color = p, (*(col if hasattr(col, '__len__') else (col,) * 3), 1)
        return nd.outputs[0]

    def noise(self, vec, scale, detail=4, rough=0.55, dist=0.0):
        return self.n('TexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]

    def bump(self, h, strength=0.3, dist=0.01):
        return self.n('Bump', Height=h, Strength=strength, Distance=dist).outputs[0]

    def pbr(self, **k):
        b = self.n('BsdfPrincipled', **k)
        self.t.links.new(b.outputs[0], self.out.inputs[0])
        return self.m

    def surface(self, sh):
        self.t.links.new(sh.outputs[0], self.out.inputs[0])
        return self.m


def simple(name, col, rough=0.5, metal=0.0, **k):
    m = NT(name).pbr(Base_Color=col, Roughness=rough, Metallic=metal, **k)
    m.diffuse_color = (*col, 1)
    return m


def travertine(name, polish=0.35, axis=0, dark=1.0):
    t = NT(name)
    p = t.n('NewGeometry')
    rnd = p.outputs['Random Per Island']
    off = t.n('CombineXYZ', X=t.math('MULTIPLY', rnd, 91.0), Y=t.math('MULTIPLY', rnd, 57.0), Z=t.math('MULTIPLY', rnd, 33.0))
    sc = [(0.55, 5.0, 5.0), (5.0, 0.55, 5.0), (0.5, 5.0, 6.0)][axis]
    v = t.vmath('ADD', t.vmath('MULTIPLY', p.outputs['Position'], sc), off)
    bands = t.noise(v, 1.6, 9, 0.62, 0.6)
    col = t.ramp(bands, [(0.30, (0.50 * dark, 0.415 * dark, 0.31 * dark)), (0.50, (0.61 * dark, 0.53 * dark, 0.415 * dark)), (0.72, (0.68 * dark, 0.61 * dark, 0.50 * dark))])
    tone = t.math('ADD', t.math('MULTIPLY', rnd, 0.16), 0.90)
    col = t.mix(1.0, col, t.n('CombineColor', Red=tone, Green=tone, Blue=tone).outputs[0], 'MULTIPLY')
    pits = t.ramp(t.noise(t.vmath('MULTIPLY', v, (2.4, 1.6, 1.6)), 6.0, 5, 0.7), [(0.64, 0.0), (0.70, 1.0)])
    col = t.mix(t.math('MULTIPLY', pits, 0.55), col, (0.23, 0.17, 0.11))
    m = t.pbr(Base_Color=col, Roughness=t.math('ADD', polish, t.math('MULTIPLY', pits, 0.4)),
              Normal=t.bump(t.math('SUBTRACT', 1.0, pits), 0.25, 0.002))
    m.diffuse_color = (0.65, 0.58, 0.47, 1)
    return m


def wood(name, light, mid, dark, grain=(9, 9, 0.55), rough=0.33):
    t = NT(name)
    tc = t.n('TexCoord').outputs['Object']
    r = t.n('ObjectInfo').outputs['Random']
    off = t.n('CombineXYZ', X=t.math('MULTIPLY', r, 40.0), Y=t.math('MULTIPLY', r, 23.0), Z=t.math('MULTIPLY', r, 11.0))
    v = t.vmath('ADD', t.vmath('MULTIPLY', tc, grain), off)
    fig = t.noise(v, 1.1, 3, 0.5, 1.6)
    fine = t.noise(t.vmath('MULTIPLY', v, (9, 9, 1.4)), 3.0, 4, 0.6)
    g = t.math('ADD', t.math('MULTIPLY', fig, 0.72), t.math('MULTIPLY', fine, 0.28))
    col = t.ramp(g, [(0.33, dark), (0.50, mid), (0.66, light)])
    tone = t.math('ADD', t.math('MULTIPLY', r, 0.12), 0.94)
    col = t.mix(1.0, col, t.n('CombineColor', Red=tone, Green=tone, Blue=tone).outputs[0], 'MULTIPLY')
    m = t.pbr(Base_Color=col, Roughness=rough, Coat_Weight=0.15, Coat_Roughness=0.2, Normal=t.bump(fine, 0.04, 0.001))
    m.diffuse_color = (*mid, 1)
    return m


def glass(name='Plate glass'):
    """Thin 1/4 in pane as a single plane: no refraction, Schlick reflection of both faces."""
    t = NT(name)
    g = t.n('NewGeometry')
    d = t.n('VectorMath', {'operation': 'DOT_PRODUCT'}, i0=g.outputs['Normal'], i1=g.outputs['Incoming']).outputs['Value']
    f = t.math('POWER', t.math('SUBTRACT', 1.0, t.math('ABSOLUTE', d), True), 5.0)
    f = t.math('ADD', 0.08, t.math('MULTIPLY', f, 0.88), True)
    mx = t.n('MixShader', i0=f)
    t.set(mx, 'i1', t.n('BsdfTransparent', Color=(0.93, 0.955, 0.94)))
    t.set(mx, 'i2', t.n('BsdfGlossy', Color=(1, 1, 1), Roughness=0.0))
    m = t.surface(mx)
    m.diffuse_color = (0.7, 0.85, 0.9, 0.25)
    return m


def white_steel():
    t = NT('White painted steel')
    p = t.n('NewGeometry').outputs['Position']
    n = t.noise(p, 1.3, 6, 0.65)
    streak = t.noise(t.vmath('MULTIPLY', p, (6, 6, 0.5)), 1.0, 5, 0.6)
    col = t.mix(t.ramp(streak, [(0.55, 0.0), (0.85, 0.35)]), (0.80, 0.795, 0.775), (0.62, 0.60, 0.55))
    m = t.pbr(Base_Color=col, Roughness=t.math('ADD', 0.30, t.math('MULTIPLY', n, 0.15)), Normal=t.bump(t.noise(p, 60, 2), 0.02, 0.001))
    m.diffuse_color = (0.85, 0.85, 0.84, 1)
    return m


def leather(name, col):
    t = NT(name)
    p = t.n('TexCoord').outputs['Object']
    vor = t.n('TexVoronoi', Vector=p, Scale=420.0).outputs[0]
    c = t.mix(t.noise(p, 9, 4), col, tuple(x * 0.6 for x in col))
    m = t.pbr(Base_Color=c, Roughness=0.38, Normal=t.bump(vor, 0.12, 0.0006))
    m.diffuse_color = (*col, 1)
    return m


def fabric(name, col, scale=900.0, trans=0.0):
    t = NT(name)
    p = t.n('TexCoord').outputs['Object']
    w = t.noise(p, scale / 4, 2)
    c = t.mix(w, col, tuple(x * 0.82 for x in col))
    d = t.n('BsdfDiffuse', Color=c, Normal=t.bump(w, 0.3, 0.002))
    m = t.m
    if trans:
        mx = t.n('MixShader', i0=trans)
        t.set(mx, 'i1', d); t.set(mx, 'i2', t.n('BsdfTranslucent', Color=c))
        t.surface(mx)
    else:
        t.surface(d)
    m.diffuse_color = (*col, 1)
    return m


def leaf(name, ramp, trans=0.45, use_obj=True):
    """Leaf colour from a ramp: per-leaf attribute 'rnd' + per-tree shift stored in the object colour (red channel)."""
    t = NT(name)
    r = t.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac']
    if use_obj:
        s = t.n('SeparateColor', Color=t.n('ObjectInfo').outputs['Color']).outputs[0]
        r = t.math('ADD', t.math('MULTIPLY', r, 0.38), t.math('MULTIPLY', s, 0.62))
    col = t.ramp(r, ramp)
    d = t.n('BsdfPrincipled', Base_Color=col, Roughness=0.5, Specular_IOR_Level=0.35)
    tr = t.n('BsdfTranslucent', Color=t.mix(1.0, col, (1.25, 1.15, 0.65), 'MULTIPLY'))
    mx = t.n('MixShader', i0=trans)
    t.set(mx, 'i1', d); t.set(mx, 'i2', tr)
    return t.surface(mx)


def bark():
    t = NT('Bark')
    p = t.n('TexCoord').outputs['Object']
    v = t.vmath('MULTIPLY', p, (8, 8, 0.8))
    ridges = t.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Vector=t.vmath('ADD', v, t.n('TexNoise', Vector=p, Scale=6.0, Detail=6.0).outputs[1]), Scale=2.2).outputs[0]
    n = t.noise(v, 4, 8, 0.7)
    h = t.math('ADD', t.ramp(ridges, [(0.0, 0.0), (0.25, 1.0)]), t.math('MULTIPLY', n, 0.8))
    col = t.ramp(t.math('MULTIPLY', h, 0.6), [(0.1, (0.030, 0.024, 0.019)), (0.6, (0.115, 0.097, 0.080)), (1.0, (0.21, 0.19, 0.165))])
    moss = t.ramp(t.noise(p, 0.9, 5, 0.6), [(0.56, 0.0), (0.72, 0.5)])
    col = t.mix(moss, col, (0.075, 0.085, 0.030))
    return t.pbr(Base_Color=col, Roughness=0.92, Normal=t.bump(h, 0.9, 0.025))


def ground():
    t = NT('Lawn soil')
    p = t.n('NewGeometry').outputs['Position']
    big, fine = t.noise(p, 0.12, 5), t.noise(p, 9.0, 6, 0.7)
    grass = t.mix(big, (0.085, 0.112, 0.026), (0.150, 0.145, 0.045))
    grass = t.mix(t.math('MULTIPLY', fine, 0.7), grass, (0.030, 0.042, 0.010))
    soil = t.mix(fine, (0.060, 0.044, 0.030), (0.150, 0.118, 0.085))
    col = t.mix(t.n('Attribute', {'attribute_name': 'dirt'}).outputs['Fac'], grass, soil)
    return t.pbr(Base_Color=col, Roughness=0.95, Specular_IOR_Level=0.1, Normal=t.bump(fine, 0.6, 0.03))


def water():
    t = NT('Fox River')
    p = t.n('NewGeometry').outputs['Position']
    h = t.noise(t.vmath('MULTIPLY', p, (0.5, 1.6, 1)), 1.4, 4)
    return t.pbr(Base_Color=(0.020, 0.028, 0.018), Roughness=0.06, Normal=t.bump(h, 0.12, 0.05))


def gravel():
    t = NT('Roof gravel')
    p = t.n('NewGeometry').outputs['Position']
    v = t.n('TexVoronoi', Vector=p, Scale=60.0)
    col = t.mix(0.6, (0.42, 0.40, 0.37), v.outputs['Color'], 'MULTIPLY')
    return t.pbr(Base_Color=col, Roughness=0.9, Normal=t.bump(v.outputs[0], 0.8, 0.02))


AUTUMN = [(0.00, (0.060, 0.115, 0.018)), (0.28, (0.150, 0.185, 0.020)), (0.48, (0.50, 0.33, 0.022)), (0.70, (0.62, 0.23, 0.018)), (0.88, (0.42, 0.075, 0.014)), (1.0, (0.24, 0.10, 0.030))]
LITTER = [(0.0, (0.46, 0.27, 0.045)), (0.35, (0.42, 0.17, 0.028)), (0.65, (0.24, 0.105, 0.040)), (1.0, (0.13, 0.075, 0.040))]
GRASS = [(0.0, (0.070, 0.115, 0.018)), (0.5, (0.140, 0.190, 0.034)), (0.82, (0.220, 0.225, 0.060)), (1.0, (0.40, 0.33, 0.14))]


def build():
    M = dict(
        steel=white_steel(), glass=glass(),
        trav=travertine('Travertine floor', 0.30), trav_ext=travertine('Travertine terrace', 0.55, 0, 0.80), trav_wall=travertine('Travertine wall', 0.42, 2),
        joint=simple('Joint', (0.10, 0.085, 0.065), 0.9), plaster=simple('White plaster', (0.80, 0.79, 0.77), 0.85),
        concrete=simple('Precast concrete', (0.36, 0.35, 0.33), 0.9),
        prima=wood('Primavera veneer', (0.79, 0.53, 0.255), (0.71, 0.445, 0.190), (0.59, 0.335, 0.125)),
        teak=wood('Teak veneer', (0.33, 0.155, 0.060), (0.24, 0.100, 0.036), (0.135, 0.050, 0.018)),
        walnut=wood('Table wood', (0.23, 0.090, 0.040), (0.155, 0.055, 0.024), (0.075, 0.025, 0.012), (0.55, 9, 9)),
        chrome=simple('Polished steel', (0.78, 0.78, 0.79), 0.07, 1.0), stainless=simple('Brushed stainless', (0.60, 0.60, 0.61), 0.26, 1.0),
        dark=simple('Dark metal', (0.025, 0.025, 0.027), 0.5, 0.6), black=simple('Tar', (0.02, 0.02, 0.02), 0.9),
        leather=leather('Cognac brown leather', (0.135, 0.042, 0.020)), black_leather=leather('Black leather', (0.018, 0.018, 0.020)),
        rug=fabric('Wool rug', (0.74, 0.71, 0.65), 500), curtain=fabric('Shantung curtain', (0.80, 0.76, 0.67), 1600, 0.45), linen=fabric('White linen', (0.80, 0.79, 0.77)),
        birch=simple('Birch log', (0.52, 0.46, 0.38), 0.8), ceramic=simple('Ceramic', (0.05, 0.075, 0.07), 0.15),
        bark=bark(), ground=ground(), water=water(), gravel=gravel(),
        leaf=leaf('Autumn leaves', AUTUMN), litter=leaf('Leaf litter', LITTER, 0.15, False), grass=leaf('Grass blades', GRASS, 0.35, False),
    )
    return M
