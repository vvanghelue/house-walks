"""Materials of the Suteki House: yellow cedar, oak floor, dark bronze frames, white folded ceilings, lawn, mulch and river stones."""
import bpy
from materials import NT, simple, wood, fabric, leaf, bark, gravel, glass

MAPLE_G = [(0.0, (.050, .120, .018)), (.5, (.105, .200, .026)), (.85, (.190, .270, .036)), (1.0, (.34, .30, .05))]
MAPLE_R = [(0.0, (.075, .010, .014)), (.5, (.170, .018, .022)), (.85, (.300, .035, .028)), (1.0, (.42, .10, .035))]
BUSH = [(0.0, (.022, .062, .016)), (.6, (.045, .110, .024)), (1.0, (.110, .180, .040))]
FIR = [(0.0, (.012, .034, .014)), (.6, (.026, .062, .022)), (1.0, (.060, .105, .034))]
PERENNIAL = [(0.0, (.050, .120, .024)), (.6, (.110, .200, .040)), (.9, (.24, .28, .07)), (1.0, (.45, .36, .12))]
GRASS = [(0.0, (.045, .115, .014)), (.6, (.085, .185, .024)), (1.0, (.17, .25, .05))]


def axes(t, k):
    """Along the grain, across it. Z: vertical boards on any wall."""
    s = t.n('SeparateXYZ', Vector=t.n('NewGeometry').outputs['Position']).outputs
    return (s[0], s[1]) if k == 'X' else (s[1], s[0]) if k == 'Y' else (s[2], t.math('ADD', s[0], s[1]))


def boards(name, k, light, mid, dark, w=.10, length=2.6, joint=.0016, rough=.45, vary=.55, gap=(.05, .03, .015), carve=0):
    """Boards of width w laid along axis k, with staggered ends, a tone per board and a fine grain."""
    t = NT(f'{name} {k}'); u, v = axes(t, k)
    row = t.math('FLOOR', t.math('DIVIDE', v, w)); r1 = t.n('TexWhiteNoise', {'noise_dimensions': '1D'}, W=row).outputs[0]
    e = t.math('ADD', t.math('DIVIDE', u, length), t.math('MULTIPLY', r1, 7.3)); col = t.math('FLOOR', e)
    rnd = t.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=t.n('CombineXYZ', X=row, Y=col)).outputs[0]
    p = t.n('CombineXYZ', X=t.math('ADD', t.math('MULTIPLY', u, .55), t.math('MULTIPLY', rnd, 37.)), Y=t.math('MULTIPLY', v, 9.), Z=t.math('MULTIPLY', rnd, 19.)).outputs[0]
    fig = t.noise(p, 1.3, 4, .55, 1.4); fine = t.noise(t.vmath('MULTIPLY', p, (1.4, 9, 1)), 3., 4, .6)
    g = t.math('ADD', t.math('MULTIPLY', t.math('ADD', t.math('MULTIPLY', fig, .7), t.math('MULTIPLY', fine, .3)), 1 - vary), t.math('MULTIPLY', rnd, vary))
    c = t.ramp(g, [(.15, dark), (.48, mid), (.85, light)])
    d1 = t.math('MULTIPLY', t.math('PINGPONG', v, w / 2), 1.); d2 = t.math('MULTIPLY', t.math('PINGPONG', e, .5), length); j = t.math('LESS_THAN', t.math('MINIMUM', d1, d2), joint)
    c = t.mix(t.math('MULTIPLY', j, .85), c, gap); h = t.math('SUBTRACT', t.math('MULTIPLY', fine, .12), j); st = .25
    if carve:                                                                                # hand-carved ripples of the entrance door
        q = t.math('SINE', t.math('ADD', t.math('MULTIPLY', v, 250.), t.math('MULTIPLY', t.math('SINE', t.math('ADD', t.math('MULTIPLY', u, 26.), t.math('MULTIPLY', rnd, 40.))), 1.3)))
        c = t.mix(t.ramp(q, [(0., .38), (.55, 0.)]), c, tuple(x * .55 for x in dark)); h = t.math('ADD', h, t.math('MULTIPLY', q, .8)); st = .5
    m = t.pbr(Base_Color=c, Roughness=rough, Specular_IOR_Level=.35, Normal=t.bump(h, st, .003)); m.diffuse_color = (*mid, 1); return m


def cedar():
    """Slats: a tone per slat."""
    t = NT('Yellow cedar'); g = t.n('NewGeometry'); r = g.outputs['Random Per Island']
    p = t.vmath('ADD', t.vmath('MULTIPLY', g.outputs['Position'], (22, 22, .9)), t.n('CombineXYZ', X=t.math('MULTIPLY', r, 31.), Y=t.math('MULTIPLY', r, 17.)).outputs[0])
    n = t.noise(p, 1.2, 5, .6, .8); c = t.ramp(t.math('ADD', t.math('MULTIPLY', r, .5), t.math('MULTIPLY', n, .5)), [(.2, (.47, .305, .150)), (.5, (.58, .400, .210)), (.8, (.67, .490, .280))])
    m = t.pbr(Base_Color=c, Roughness=.5, Specular_IOR_Level=.3); m.diffuse_color = (.59, .385, .18, 1); return m


def rubble():
    """Dry stone wall and stone kerbs."""
    t = NT('Garden wall'); p = t.n('NewGeometry').outputs['Position']
    w = t.vmath('ADD', p, t.vmath('MULTIPLY', t.n('TexNoise', Vector=p, Scale=3., Detail=3.).outputs[1], (.10, .10, .10))); kw = dict(Vector=t.vmath('MULTIPLY', w, (1, 1, 1.35)), Scale=4.2, Randomness=.9)
    e = t.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, **kw).outputs[0]; r = t.n('SeparateColor', Color=t.n('TexVoronoi', **kw).outputs['Color']).outputs[0]
    n = t.noise(p, 14, 7, .7); c = t.ramp(t.math('ADD', t.math('MULTIPLY', r, .6), t.math('MULTIPLY', n, .4)), [(.2, (.115, .108, .100)), (.45, (.215, .200, .175)), (.65, (.30, .265, .205)), (.85, (.36, .345, .315))])
    j = t.ramp(e, [(.008, 1.), (.045, 0.)]); c = t.mix(j, c, (.040, .036, .031))
    return t.pbr(Base_Color=c, Roughness=.9, Specular_IOR_Level=.25, Normal=t.bump(t.math('SUBTRACT', t.math('MULTIPLY', n, .35), j), .9, .03))


def stone():
    """Boulders and the pale stones of the dry stream."""
    t = NT('Boulder'); p = t.n('NewGeometry').outputs['Position']; r = t.n('ObjectInfo').outputs['Random']
    n = t.noise(p, 3.2, 8, .66); fine = t.noise(p, 22, 6, .7)
    c = t.ramp(t.math('ADD', t.math('MULTIPLY', n, .62), t.math('MULTIPLY', r, .38)), [(.25, (.125, .118, .108)), (.5, (.265, .250, .225)), (.78, (.43, .415, .385))])
    c = t.mix(t.math('MULTIPLY', fine, .45), c, (.10, .092, .080)); c = t.mix(t.ramp(t.noise(p, 1.1, 5, .6), [(.60, 0.), (.72, .5)]), c, (.24, .165, .095))
    return t.pbr(Base_Color=c, Roughness=.9, Specular_IOR_Level=.3, Normal=t.bump(t.math('ADD', fine, t.math('MULTIPLY', n, 1.6)), 1., .05))


def garden():
    """Ground: attributes choose lawn (1), bark mulch (0) and gravel."""
    t = NT('Garden'); p = t.n('NewGeometry').outputs['Position']; at = lambda n: t.n('Attribute', {'attribute_name': n}).outputs['Fac']
    big, fine = t.noise(p, .25, 4), t.noise(p, 14, 7, .72); chips = t.n('TexVoronoi', Vector=t.vmath('MULTIPLY', p, (1, 1.7, 1)), Scale=34.).outputs
    lawn = t.mix(big, (.066, .135, .020), (.105, .165, .030)); lawn = t.mix(t.math('MULTIPLY', fine, .7), lawn, (.020, .050, .008))
    mul = t.mix(t.n('SeparateColor', Color=chips['Color']).outputs[0], (.034, .020, .014), (.125, .064, .040)); mul = t.mix(t.math('MULTIPLY', fine, .5), mul, (.028, .018, .013))
    wild = t.mix(big, (.050, .080, .018), (.140, .135, .045)); wild = t.mix(t.math('MULTIPLY', fine, .6), wild, (.045, .040, .020))
    grv = t.mix(t.n('SeparateColor', Color=t.n('TexVoronoi', Vector=p, Scale=45.).outputs['Color']).outputs[0], (.13, .125, .115), (.40, .39, .365))
    c = t.mix(at('wild'), mul, wild); c = t.mix(at('lawn'), c, lawn); c = t.mix(at('gravel'), c, grv)
    return t.pbr(Base_Color=c, Roughness=.95, Specular_IOR_Level=.12, Normal=t.bump(t.math('ADD', fine, chips['Distance']), .6, .02))


def shingle():
    t = NT('Roof shingles'); p = t.n('NewGeometry').outputs['Position']; s = t.n('SeparateXYZ', Vector=p).outputs
    row = t.math('FLOOR', t.math('DIVIDE', s[2], .033)); q = t.n('CombineXYZ', X=t.math('ADD', t.math('MULTIPLY', t.math('ADD', s[0], s[1]), 4.), t.math('MULTIPLY', row, .37)), Y=row).outputs[0]
    r = t.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=t.vmath('FLOOR', q, (0, 0, 0))).outputs[0]
    c = t.mix(r, (.070, .066, .062), (.098, .093, .088)); return t.pbr(Base_Color=t.mix(t.math('MULTIPLY', t.noise(p, 40, 4), .5), c, (.05, .047, .045)), Roughness=.92, Specular_IOR_Level=.2)


def emission(name, col, e, base=(.8, .8, .78)):
    return NT(name).pbr(Base_Color=base, Roughness=.6, Emission_Color=col, Emission_Strength=e)


def build():
    C = ((.66, .475, .270), (.555, .375, .190), (.42, .265, .125)); K = ((.63, .475, .285), (.50, .355, .195), (.36, .24, .12)); O = ((.54, .345, .180), (.425, .250, .118), (.29, .155, .068))
    M = {f'cedar{k}': boards('Cedar boards', k, *C, w=.128, length=3.2, vary=.42) for k in 'XYZ'}
    M.update({f'deck{k}': boards('Deck boards', k, *K, w=.140, length=3.6, joint=.0032, rough=.62, vary=.40) for k in 'YZ'}); M.update({f'oak{k}': boards('Oak floor', k, *O, w=.127, length=1.7, joint=.0007, rough=.36, vary=.55) for k in 'YZ'})
    M.update(carved=boards('Carved cedar', 'Z', *C, w=.30, length=1.9, joint=.0008, carve=1), slat=cedar(), glass=glass(), frame=simple('Dark bronze', (.020, .018, .017), .42), black=simple('Black wall', (.022, .022, .023), .6), steel=simple('Steel', (.5, .5, .5), .3, 1.),
        plaster=simple('White paint', (.79, .775, .745), .85), ceiling=simple('White ceiling', (.80, .79, .765), .9), shingle=shingle(), concrete=simple('Concrete', (.215, .195, .175), .85), wall=rubble(), rock=stone(), ground=garden(), gravel=gravel(),
        oak=wood('Oak joinery', (.56, .36, .19), (.45, .275, .135), (.33, .185, .085)), quartz=simple('White quartz', (.80, .79, .77), .16), tile=simple('Pale tile', (.60, .58, .54), .3), ceramic=simple('Ceramic', (.80, .79, .76), .15),
        linen=fabric('Oatmeal wool', (.60, .55, .48), 700), white=fabric('White linen', (.76, .74, .70), 700), rug=fabric('Rug', (.27, .235, .195), 500), shade=fabric('Woven shade', (.22, .25, .235), 500), leather=simple('Charcoal leather', (.045, .045, .048), .45), clay=simple('Dark clay', (.075, .072, .070), .7), art=fabric('Canvas', (.36, .36, .33), 300),
        led=emission('Light line', (1., .72, .42), 1.0), lamp=emission('Lamp glass', (1., .80, .55), .6), screen=simple('Screen', (.012, .012, .014), .15), soil=simple('Soil', (.05, .034, .022), .95),
        bark=bark(), maple=leaf('Green maple', MAPLE_G, .5), redmaple=leaf('Red maple', MAPLE_R, .4), bush=leaf('Shrub', BUSH, .25), fir=leaf('Fir', FIR, .12), flower=leaf('Perennials', PERENNIAL, .4, False), grass=leaf('Lawn blades', GRASS, .35, False))
    return M
