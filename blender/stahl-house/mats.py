"""Materials of the Stahl House as photographed in 1960: taupe steel, pale roof deck, smooth concrete, mahogany kitchen, white panels, dry hillside."""
import bpy
from materials import NT, simple, wood, fabric, leaf, bark, gravel, glass

OLIVE = [(0.0, (.040, .062, .022)), (.6, (.085, .115, .040)), (1.0, (.17, .19, .085))]
SAGE = [(0.0, (.045, .055, .026)), (.55, (.100, .110, .052)), (.85, (.19, .175, .085)), (1.0, (.30, .23, .11))]
CYPRESS = [(0.0, (.012, .028, .012)), (.6, (.026, .052, .020)), (1.0, (.055, .085, .032))]
STRAW = [(0.0, (.20, .135, .050)), (.5, (.36, .255, .100)), (.85, (.50, .37, .165)), (1.0, (.26, .27, .085))]


def concrete(name, col, rough, stain=.35, bump=.12):
    """Trowelled concrete: soft clouds, a few pale and dark stains."""
    t = NT(name); p = t.n('NewGeometry').outputs['Position']; a, b, f = t.noise(p, .55, 6, .62, .8), t.noise(p, 2.6, 6, .65), t.noise(p, 45, 4, .7)
    g = t.math('ADD', t.math('MULTIPLY', a, .6), t.math('MULTIPLY', b, .4)); c = t.ramp(g, [(.30, tuple(x * (1 - stain) for x in col)), (.5, col), (.72, tuple(min(1, x * (1 + stain * .45)) for x in col))])
    c = t.mix(t.math('MULTIPLY', t.ramp(f, [(.45, 0.), (.75, 1.)]), .22), c, tuple(x * .55 for x in col))
    m = t.pbr(Base_Color=c, Roughness=rough, Specular_IOR_Level=.4, Normal=t.bump(f, bump, .002)); m.diffuse_color = (*col, 1); return m


def tiles(name, a, b, size=.05, rough=.2):
    t = NT(name); p = t.n('NewGeometry').outputs['Position']; k = t.n('TexVoronoi', {'distance': 'CHEBYCHEV'}, Vector=p, Scale=1 / size, Randomness=0.); r = t.n('TexWhiteNoise', Vector=t.vmath('FLOOR', t.vmath('MULTIPLY', p, (1 / size,) * 3), (0, 0, 0))).outputs[0]
    c = t.mix(r, a, b); j = t.math('GREATER_THAN', k.outputs[0], .46); return t.pbr(Base_Color=t.mix(t.math('MULTIPLY', j, .5), c, (.7, .72, .72)), Roughness=rough)


def stone():
    t = NT('Hearth stone'); g = t.n('NewGeometry'); p = g.outputs['Position']; r = g.outputs['Random Per Island']; n, f = t.noise(p, 5, 8, .68), t.noise(p, 30, 6, .7)
    c = t.ramp(t.math('ADD', t.math('MULTIPLY', n, .5), t.math('MULTIPLY', r, .5)), [(.2, (.090, .080, .070)), (.45, (.200, .172, .140)), (.62, (.300, .245, .180)), (.85, (.37, .345, .30))])
    return t.pbr(Base_Color=t.mix(t.math('MULTIPLY', f, .5), c, (.07, .06, .05)), Roughness=.92, Specular_IOR_Level=.25, Normal=t.bump(t.math('ADD', f, t.math('MULTIPLY', n, 1.8)), 1., .03))


def hillside(name='Hillside', only=None):
    """Dry slope of the Hollywood Hills. Attributes: gravel, straw (dry grass), paved. only: a test panel of one of them."""
    t = NT(name); p = t.n('NewGeometry').outputs['Position']; at = lambda n: t.n('Attribute', {'attribute_name': n}).outputs['Fac'] if not only else float(n == only); big, mid, fine = t.noise(p, .10, 5), t.noise(p, 1.1, 6, .65), t.noise(p, 11, 7, .72)
    soil = t.mix(big, (.225, .150, .080), (.300, .222, .138)); soil = t.mix(t.math('MULTIPLY', fine, .75), soil, (.105, .068, .042)); soil = t.mix(t.ramp(mid, [(.58, 0.), (.70, .6)]), soil, (.36, .285, .20))
    dry = t.mix(mid, (.235, .165, .066), (.420, .310, .135)); dry = t.mix(t.math('MULTIPLY', fine, .6), dry, (.115, .080, .034)); dry = t.mix(t.ramp(big, [(.52, 0.), (.68, .55)]), dry, (.110, .125, .045))
    v = t.n('TexVoronoi', Vector=p, Scale=34.).outputs; peb = t.mix(t.n('SeparateColor', Color=v['Color']).outputs[0], (.23, .19, .145), (.56, .50, .42)); peb = t.mix(t.ramp(v['Distance'], [(.35, 0.), (.75, .8)]), peb, (.07, .055, .042))
    road = t.mix(fine, (.075, .073, .070), (.125, .120, .115)); pav = t.mix(mid, (.30, .28, .25), (.40, .375, .335))
    c = t.mix(at('straw'), soil, dry); c = t.mix(at('gravel'), c, peb); c = t.mix(at('road'), c, road); c = t.mix(at('paved'), c, pav)
    return t.pbr(Base_Color=c, Roughness=.95, Specular_IOR_Level=.12, Normal=t.bump(t.math('ADD', fine, t.math('MULTIPLY', v['Distance'], .6)), .7, .03))


def emission(name, col, e, base=(.8, .8, .78), rough=.35):
    return NT(name).pbr(Base_Color=base, Roughness=rough, Emission_Color=col, Emission_Strength=e)


def pool_water():
    """Still water seen from above: sky and house mirrored, a blue-green tint through it. Hidden while light is baked."""
    t = NT('Pool water'); g = t.n('NewGeometry'); p = g.outputs['Position']; h = t.noise(p, 1.5, 3, .5, .4); n = t.bump(h, .10, .05)
    fr = t.n('Fresnel', IOR=1.33, Normal=n); mx = t.n('MixShader', i0=fr); t.set(mx, 'i1', t.n('BsdfTransparent', Color=(.50, .80, .82))); t.set(mx, 'i2', t.n('BsdfGlossy', Color=(1, 1, 1), Roughness=0., Normal=n)); m = t.surface(mx); m.diffuse_color = (.2, .6, .7, .5); return m


def succulent():
    """Agaves, cacti and palms: colour stored in the faces."""
    t = NT('Succulents'); c = t.n('Attribute', {'attribute_name': 'tint'}).outputs['Color']; return t.pbr(Base_Color=c, Roughness=.7, Specular_IOR_Level=.12)


# ---------------------------------------------------------------- the city: every colour fades into the haze with distance
def hazed(t, sh, k=1.):
    d = t.n('CameraData').outputs['View Distance']; L = t.n('Value'); L.label = 'haze length'; L.outputs[0].default_value = 15000.
    f = t.math('SUBTRACT', 1., t.math('EXPONENT', t.math('MULTIPLY', t.math('DIVIDE', d, L), -k))); e = t.n('Emission', Color=(.62, .68, .76), Strength=1.); e.label = 'haze'; mx = t.n('MixShader', i0=f); t.set(mx, 'i1', sh); t.set(mx, 'i2', e); return t.surface(mx)


def city():
    t = NT('City buildings'); g = t.n('NewGeometry'); r = t.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac']; tall = t.n('Attribute', {'attribute_name': 'tall'}).outputs['Fac']; p = g.outputs['Position']; s = t.n('SeparateXYZ', Vector=p).outputs; nz = t.n('SeparateXYZ', Vector=g.outputs['Normal']).outputs[2]
    wall = t.ramp(r, [(0., (.26, .22, .17)), (.3, (.38, .34, .28)), (.6, (.46, .43, .38)), (.8, (.30, .21, .14)), (1., (.50, .47, .42))]); roof = t.ramp(t.math('FRACT', t.math('MULTIPLY', r, 7.13)), [(0., (.23, .21, .19)), (.35, (.44, .42, .39)), (.6, (.17, .15, .14)), (.8, (.25, .105, .055)), (1., (.15, .125, .11))])
    fl = t.math('FLOOR', t.math('DIVIDE', s[2], 3.6)); col = t.math('FLOOR', t.math('DIVIDE', t.math('ADD', s[0], t.math('MULTIPLY', s[1], 1.37)), 4.2)); w = t.n('TexWhiteNoise', {'noise_dimensions': '3D'}, Vector=t.n('CombineXYZ', X=fl, Y=col, Z=r)).outputs[0]
    band = t.math('LESS_THAN', t.math('FRACT', t.math('DIVIDE', s[2], 3.6)), .55); up = t.math('GREATER_THAN', nz, .5); wall = t.mix(t.math('MULTIPLY', band, .62), wall, (.085, .10, .12)); c = t.mix(up, wall, roof)
    lit = t.math('MULTIPLY', t.math('MULTIPLY', t.math('GREATER_THAN', w, t.math('SUBTRACT', .88, t.math('MULTIPLY', tall, .30))), band), t.math('SUBTRACT', 1., up)); st = t.n('Value'); st.label = 'windows'; st.outputs[0].default_value = 0.
    b = t.n('BsdfPrincipled', Base_Color=c, Roughness=.8, Emission_Color=(1., .72, .42), Emission_Strength=t.math('MULTIPLY', lit, st)); return hazed(t, b)


def cityground():
    """Asphalt, yards and lawns; the street grid is drawn from the position (blocks of 100 x 200 m, a boulevard every 800 m)."""
    t = NT('City ground'); p = t.n('NewGeometry').outputs['Position']; s = t.n('SeparateXYZ', Vector=p).outputs; line = lambda v, step, w: t.math('LESS_THAN', t.math('PINGPONG', v, step / 2), w / 2)
    n, f = t.noise(p, .012, 5, .6), t.noise(p, .11, 5, .7); c = t.mix(n, (.115, .125, .070), (.235, .205, .150)); c = t.mix(t.math('MULTIPLY', f, .8), c, (.070, .080, .045)); street = t.math('MAXIMUM', t.math('MAXIMUM', line(s[0], 100., 13.), line(s[1], 200., 13.)), t.math('MAXIMUM', line(s[0], 800., 30.), line(s[1], 800., 30.)))
    hill = t.n('Attribute', {'attribute_name': 'hill'}).outputs['Fac']; c = t.mix(street, c, (.150, .148, .145)); c = t.mix(hill, c, t.mix(n, (.075, .080, .036), (.235, .175, .085))); sea = t.n('Attribute', {'attribute_name': 'sea'}).outputs['Fac']; c = t.mix(sea, c, (.045, .07, .09))
    st = t.n('Value'); st.label = 'streets'; st.outputs[0].default_value = 0.; big = t.math('MAXIMUM', line(s[0], 800., 22.), line(s[1], 800., 22.)); glow = t.math('MULTIPLY', t.math('MULTIPLY', t.math('ADD', street, t.math('MULTIPLY', big, 1.2)), t.math('SUBTRACT', 1., hill)), st)
    return hazed(t, t.n('BsdfPrincipled', Base_Color=c, Roughness=.9, Emission_Color=(1., .50, .18), Emission_Strength=glow))


def citytrees():
    t = NT('City trees'); r = t.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac']; return hazed(t, t.n('BsdfPrincipled', Base_Color=t.ramp(r, [(0., (.020, .038, .014)), (.6, (.048, .070, .024)), (1., (.095, .105, .040))]), Roughness=.9))


def citylights():
    t = NT('City lights'); e = t.n('Emission', Color=t.n('Attribute', {'attribute_name': 'tint'}).outputs['Color'], Strength=1.); e.label = 'lights'; m = t.surface(e); m.cycles.emission_sampling = 'NONE'; return m


def build():
    M = dict(
        steel=simple('Taupe steel', (.235, .195, .170), .45), fascia=simple('Cream steel', (.60, .55, .47), .5), deck=simple('Roof deck', (.60, .57, .52), .55), deckwall=simple('Wall deck', (.265, .235, .205), .55), gravel=gravel(), glass=glass(),
        plaster=simple('White paint', (.77, .745, .70), .85), ceiling=simple('White ceiling', (.78, .77, .74), .9), plasterout=simple('Outside plaster', (.62, .575, .51), .9), hood=simple('Hood panel', (.80, .79, .765), .7),
        floor=concrete('Concrete floor', (.46, .425, .37), .30, .28, .05), terrace=concrete('Concrete terrace', (.44, .405, .36), .75, .32), concrete=concrete('Rough concrete', (.33, .30, .265), .9, .4, .5),
        pool=concrete('Pool plaster', (.46, .70, .74), .7, .10, .05), pooltile=tiles('Pool tiles', (.10, .30, .40), (.22, .50, .58)), water=pool_water(), bluetile=tiles('Blue mosaic', (.28, .44, .54), (.44, .60, .68), .025),
        mahogany=wood('Mahogany', (.40, .205, .098), (.295, .138, .062), (.175, .074, .034), rough=.38), log=simple('Firewood', (.21, .135, .080), .9), stone=stone(), soil=simple('Soil', (.060, .042, .030), .95), soot=simple('Soot', (.020, .018, .017), .95), counter=simple('White laminate', (.80, .79, .75), .22),
        black=simple('Black lacquer', (.022, .020, .019), .4), dark=simple('Cabinet inside', (.030, .024, .020), .8), whitesteel=simple('White steel', (.76, .75, .72), .4), chrome=simple('Chrome', (.62, .62, .62), .15, 1.), sink=simple('Sink steel', (.30, .30, .30), .3, 1.), mirror=simple('Mirror', (.80, .82, .82), .02, 1.),
        yellow=fabric('Mustard wool', (.62, .365, .050), 700), orange=fabric('Orange wool', (.62, .175, .045), 700), red=simple('Red enamel', (.46, .045, .025), .25), blue=fabric('Navy wool', (.045, .070, .185), 700), tweed=fabric('Grey tweed', (.52, .51, .48), 420), white=fabric('White linen', (.76, .74, .70), 700), cord=fabric('White cord', (.72, .70, .65), 700), curtain=fabric('Curtain', (.70, .66, .58), 1200, .4),
        rug1=fabric('Rug rust', (.42, .175, .052), 500), rug2=fabric('Rug gold', (.56, .325, .085), 500), rug3=fabric('Rug brown', (.255, .130, .055), 500), straw=fabric('Straw mat', (.40, .335, .160), 400), blueglaze=simple('Blue glaze', (.050, .175, .300), .15), whitepot=simple('White ceramic', (.78, .765, .73), .3), ceramic=simple('Ceramic', (.80, .79, .76), .15),
        frosted=simple('Frosted panel', (.50, .47, .42), .35), pink=simple('Pink enamel', (.70, .40, .37), .25), screen=simple('Dark glass', (.014, .013, .013), .12), luminous=emission('Luminous ceiling', (1., .97, .90), .8), globe=emission('Globe glass', (1., .82, .56), .5), ember=emission('Embers', (1., .30, .05), 1.),
        slope0=simple('Slope plaster 0', (.46, .37, .27), .9), slope1=simple('Slope plaster 1', (.55, .51, .44), .9), slope2=simple('Slope plaster 2', (.33, .22, .14), .9), sloperoof=simple('Slope roof', (.40, .37, .33), .9), rooftile=simple('Roof tiles', (.34, .125, .062), .85), slopeglass=emission('Slope windows', (1., .70, .38), 0., (.05, .06, .07), .1), ground=hillside(), pebble=hillside('Pebble panel', 'gravel'), bark=bark(), olive=leaf('Olive leaves', OLIVE, .3), sage=leaf('Chaparral', SAGE, .22), cypress=leaf('Cypress', CYPRESS, .1), dry=leaf('Dry grass', STRAW, .35, False), succulent=succulent(), city=city(), cityground=cityground(), citytrees=citytrees(), citylights=citylights())
    return M
