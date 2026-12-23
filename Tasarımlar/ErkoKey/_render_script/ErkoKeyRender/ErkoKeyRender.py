# TacticalAnahtarlik.py  —  Fusion 360 scripti
# Seeed XIAO ESP32-C3 + 1.69" ST7789 ekran + MPU6050 + 603035 LiPo + 6x6 tact buton icin
# tactical/rugged anahtarlik kutusu (On_Kabuk + Arka_Kapak + Buton_Basligi + referans parcalar).
#
# Kullanim: Fusion > Utilities > ADD-INS > Scripts and Add-Ins > (+) > bu klasoru sec > Run
# Olculeri degistirmek icin asagidaki P sozlugunu duzenleyip tekrar calistir (her calistirmada yeni tasarim acar).
import math

# ---------------- PARAMETRELER (mm) ----------------
P = dict(
    # ic bosluk (alt bolum: pil + elektronik)
    # v2: olculer AZ-Delivery 1.69" TFT cizimine gore (Datasheets/1.69inch_TFT_olcu_cizimi.png)
    CAV_W=32.4, CAV_L=48.6, CAV_R=1.5,     # genislik pile gore (etek ici >= 30.0), boy ekrana gore
    WALL_SIDE=2.8, WALL_END=2.0,
    # ekran modulu (genel 1.69" ST7789 breakout, pin header SOKULMUS)
    DISP_W=31.0, DISP_L=48.0, DISP_PCB_T=1.2, GLASS_T=1.56, DISP_BACK=1.0,
    GLASS_W=30.07, GLASS_L=37.43, GLASS_TOP_GAP=5.28,
    POCKET_CLR=0.25,               # cizim toleransi +-0.20
    # ekran montaj delikleri (kenarlardan 2.5 mm, 26.0 x 43.0 aralik, delik ~2.0)
    DH_X=13.0, DH_Y=21.5, PEG_D=1.7, PEG_L=1.0, PAD_D=3.2,
    LIP=0.8,                       # cam ustundeki on cerceve kalinligi
    WIN_W=28.4, WIN_H=33.0, WIN_R=3.5, WIN_DY=1.3,   # pencere (aktif alan 27.97x32.63, merkez PCB ortasinin 1.3 ustu)
    # kapak (arka)
    PLATE=1.2, Z_SPLIT=4.0, SKIRT_H=2.6, SKIRT_T=0.9, FIT=0.15,
    BUMP=0.35, GROOVE=0.45,
    # pil 603035
    BAT_W=30.0, BAT_L=35.5, BAT_T=6.2,
    # XIAO ESP32-C3
    XIAO_W=17.8, XIAO_L=21.0, XIAO_PCB=1.0, XIAO_T=4.3, XIAO_X=-0.8,
    USB_W=9.4, USB_H=3.6, USB_REC_W=12.6, USB_REC_H=7.0, USB_REC_WALL=1.0,
    # MPU6050 GY-521 (pinsiz)
    MPU_W=21.0, MPU_L=16.0, MPU_T=2.8,
    # 6x6x5 tact buton
    SW=6.0, SW_H=5.0, SW_Y=-18.0, BTN_HOLE=3.9, BTN_SHAFT=3.5, BTN_FLANGE=6.0,
    BTN_FLANGE_T=0.75, BTN_OUT=1.0,
    # dis form
    CORNER_CH=4.0, CORNER_R=2.0, EDGE_FRONT=1.6, EDGE_BACK=1.2,
    BEZEL_W=2.2, BEZEL_H=0.8, BEZEL_CH=0.5,
    GRIP_N=5, GRIP_W=1.0, GRIP_D=0.7, GRIP_PITCH=2.6, GRIP_Y=5.0,
    GUARD_OUT=1.3, GUARD_W=1.6,
    CHEV_W=9.0, CHEV_H=1.8, CHEV_T=0.9, CHEV_PITCH=1.8, CHEV_Y=-24.2, CHEV_D=0.4,   # pencere asagi indi, serit kuculdu
    LUG_W=11.0, LUG_T=4.4, LUG_HOLE=5.0, LUG_UP=4.5,
)


def derived(p=P):
    d = dict(p)
    d['A'] = p['CAV_W'] / 2 + p['WALL_SIDE']          # dis yari genislik
    d['B'] = p['CAV_L'] / 2 + p['WALL_END']         # dis yari boy (kulaksiz)
    d['Z_BAT0'] = p['PLATE']
    d['Z_BAT1'] = p['PLATE'] + p['BAT_T']
    d['Z_E0'] = d['Z_BAT1'] + 0.2
    d['Z_E1'] = d['Z_E0'] + p['XIAO_T']
    d['Z_D0'] = d['Z_E1'] + 0.2                  # ekran cebi baslangici
    d['Z_PCB0'] = d['Z_D0'] + p['DISP_BACK']
    d['Z_GLASS0'] = d['Z_PCB0'] + p['DISP_PCB_T']
    d['Z_GLASS1'] = d['Z_GLASS0'] + p['GLASS_T']
    d['H'] = d['Z_GLASS1'] + p['LIP']
    d['H_TOT'] = d['H'] + p['BEZEL_H']
    d['POCK_W'] = p['DISP_W'] + 2 * p['POCKET_CLR']
    d['POCK_L'] = p['DISP_L'] + 2 * p['POCKET_CLR']
    d['SW_Z'] = (d['Z_SPLIT'] + d['Z_D0']) / 2 + 1.0
    d['CAV_X1'] = p['CAV_W'] / 2
    d['CAV_Y0'] = -p['CAV_L'] / 2
    d['USB_Z'] = d['Z_E0'] + p['XIAO_PCB'] + 1.6
    return d


# --------- poligon koselerini yuvarlatip line/arc segmentleri uretir ---------
def fillet_polygon(pts):
    """pts: [(x, y, r), ...] CCW. Donus: [('L', p1, p2) | ('A', p1, pm, p2)]"""
    n = len(pts)
    corners = []
    for i in range(n):
        x, y, r = pts[i]
        ax, ay, _ = pts[i - 1]
        bx, by, _ = pts[(i + 1) % n]
        u1 = (ax - x, ay - y); l1 = math.hypot(*u1); u1 = (u1[0] / l1, u1[1] / l1)
        u2 = (bx - x, by - y); l2 = math.hypot(*u2); u2 = (u2[0] / l2, u2[1] / l2)
        if r <= 0:
            corners.append(((x, y), None, (x, y)))
            continue
        cosang = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        th = math.acos(cosang) / 2
        t = r / math.tan(th)
        t1 = (x + u1[0] * t, y + u1[1] * t)
        t2 = (x + u2[0] * t, y + u2[1] * t)
        bis = (u1[0] + u2[0], u1[1] + u2[1]); lb = math.hypot(*bis); bis = (bis[0] / lb, bis[1] / lb)
        dm = r / math.sin(th) - r
        pm = (x + bis[0] * dm, y + bis[1] * dm)
        corners.append((t1, pm, t2))
    segs = []
    for i in range(n):
        t1, pm, t2 = corners[i]
        if pm is not None:
            segs.append(('A', t1, pm, t2))
        nt1 = corners[(i + 1) % n][0]
        if math.hypot(nt1[0] - t2[0], nt1[1] - t2[1]) > 1e-6:
            segs.append(('L', t2, nt1))
    return segs


def rrect(w, l, r, cx=0.0, cy=0.0):
    hw, hl = w / 2, l / 2
    return fillet_polygon([(cx - hw, cy - hl, r), (cx + hw, cy - hl, r),
                           (cx + hw, cy + hl, r), (cx - hw, cy + hl, r)])


def outer_outline(d):
    """Pahli koseli sekizgen dis profil."""
    A, B, c, r = d['A'], d['B'], d['CORNER_CH'], d['CORNER_R']
    return fillet_polygon([
        (-A + c, -B, r), (A - c, -B, r), (A, -B + c, r), (A, B - c, r),
        (A - c, B, r), (-A + c, B, r), (-A, B - c, r), (-A, -B + c, r)])


def chevron(d, y0):
    w, h, t = d['CHEV_W'] / 2, d['CHEV_H'], d['CHEV_T']
    return fillet_polygon([(-w, y0, 0), (0, y0 + h, 0), (w, y0, 0),
                           (w, y0 + t, 0), (0, y0 + h + t, 0), (-w, y0 + t, 0)])


def lug_outline(d):
    """Anahtarlik halkasi tirnagi (obround), ust ortada."""
    B, w = d['B'], d['LUG_W']
    r = w / 2
    yc = B + d['LUG_UP']
    y0 = B - 2.0
    return [('L', (-r, y0), (r, y0)), ('L', (r, y0), (r, yc)),
            ('A', (r, yc), (0, yc + r), (-r, yc)), ('L', (-r, yc), (-r, y0))]


# =====================================================================
#                    FUSION 360 MODELLEME KISMI
#  (Fusion API icte cm kullanir; tum olculer mm yazilip CM ile cevrilir)
# =====================================================================
import adsk.core, adsk.fusion, traceback

CM = 0.1
_app = None
_tbm = None


def pt(x, y, z=0.0):
    return adsk.core.Point3D.create(x * CM, y * CM, z * CM)


def vi(mm):
    return adsk.core.ValueInput.createByReal(mm * CM)


def coll(items):
    c = adsk.core.ObjectCollection.create()
    for i in items:
        c.add(i)
    return c


def _closest(curve, x, y):
    best, bd = None, 1e9
    for sp in (curve.startSketchPoint, curve.endSketchPoint):
        g = sp.geometry
        dd = (g.x - x * CM) ** 2 + (g.y - y * CM) ** 2
        if dd < bd:
            best, bd = sp, dd
    return best


def draw_loop(sketch, segs):
    """line/arc segmentlerini ciz, uc noktalari birlestir."""
    lines = sketch.sketchCurves.sketchLines
    arcs = sketch.sketchCurves.sketchArcs
    curves = []
    for s in segs:
        if s[0] == 'L':
            curves.append((lines.addByTwoPoints(pt(*s[1]), pt(*s[2])), s[1], s[2]))
        else:
            curves.append((arcs.addByThreePoints(pt(*s[1]), pt(*s[2]), pt(*s[3])), s[1], s[3]))
    n = len(curves)
    for i in range(n):
        a, _, a_end = curves[i]
        b, b_start, _ = curves[(i + 1) % n]
        try:
            pa = _closest(a, *a_end)
            pb = _closest(b, *b_start)
            if pa != pb:
                pa.merge(pb)
        except Exception:
            pass


def new_sketch(comp, name, loops):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = name
    sk.isComputeDeferred = True
    for segs in loops:
        draw_loop(sk, segs)
    sk.isComputeDeferred = False
    return sk


def rect_segs(x0, x1, y0, y1):
    return [('L', (x0, y0), (x1, y0)), ('L', (x1, y0), (x1, y1)),
            ('L', (x1, y1), (x0, y1)), ('L', (x0, y1), (x0, y0))]


def profiles(sk, loops=None):
    out = []
    for i in range(sk.profiles.count):
        p = sk.profiles.item(i)
        if loops is None or p.profileLoops.count == loops:
            out.append(p)
    return out


def biggest_profile(sk):
    ps = profiles(sk)
    return max(ps, key=lambda p: p.areaProperties().area)


def extrude(comp, prof, z0, h, op, body=None, name=None):
    ext = comp.features.extrudeFeatures
    src = prof if not isinstance(prof, list) else (prof[0] if len(prof) == 1 else coll(prof))
    inp = ext.createInput(src, op)
    inp.setDistanceExtent(False, vi(h))
    if abs(z0) > 1e-9:
        inp.startExtent = adsk.fusion.OffsetStartDefinition.create(vi(z0))
    if body is not None:
        inp.participantBodies = [body]
    f = ext.add(inp)
    if name:
        f.name = name
    return f


def planar_face_at(body, z):
    for f in body.faces:
        if f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType:
            continue
        n = f.geometry.normal
        if abs(abs(n.z) - 1.0) < 1e-6 and abs(f.pointOnFace.z - z * CM) < 1e-5:
            return f
    return None


def fillet_outer_loop(comp, body, z, r, name=None):
    face = planar_face_at(body, z)
    if face is None:
        return None
    edges = []
    for lp in face.loops:
        if lp.isOuter:
            edges += [e for e in lp.edges]
    fi = comp.features.filletFeatures.createInput()
    try:
        fi.edgeSetInputs.addConstantRadiusEdgeSet(coll(edges), vi(r), True)
    except Exception:
        fi.addConstantRadiusEdgeSet(coll(edges), vi(r), True)
    f = comp.features.filletFeatures.add(fi)
    if name:
        f.name = name
    return f


def chamfer_outer_loop(comp, body, z, dist, name=None):
    face = planar_face_at(body, z)
    if face is None:
        return None
    edges = []
    for lp in face.loops:
        if lp.isOuter:
            edges += [e for e in lp.edges]
    ch = comp.features.chamferFeatures
    try:
        ci = ch.createInput2()
        ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(coll(edges), vi(dist), True)
    except Exception:
        ci = ch.createInput(coll(edges), True)
        ci.setToEqualDistance(vi(dist))
    f = ch.add(ci)
    if name:
        f.name = name
    return f


# ----- gecici BRep yardimcilari (yan yuzeylerdeki delikler icin) -----
def tbox(x0, x1, y0, y1, z0, z1):
    c = adsk.core.Point3D.create((x0 + x1) / 2 * CM, (y0 + y1) / 2 * CM, (z0 + z1) / 2 * CM)
    obb = adsk.core.OrientedBoundingBox3D.create(
        c, adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
        (x1 - x0) * CM, (y1 - y0) * CM, (z1 - z0) * CM)
    return _tbm.createBox(obb)


def tcyl(p1, p2, r):
    return _tbm.createCylinderOrCone(pt(*p1), r * CM, pt(*p2), r * CM)


def tunion(bodies):
    base = bodies[0]
    for b in bodies[1:]:
        _tbm.booleanOperation(base, b, adsk.fusion.BooleanTypes.UnionBooleanType)
    return base


def trrect_y(y0, y1, xc, zc, w, h, r):
    """Y ekseni boyunca uzanan yuvarlak koseli prizma."""
    parts = []
    if w - 2 * r > 0.05:
        parts.append(tbox(xc - w / 2 + r, xc + w / 2 - r, y0, y1, zc - h / 2, zc + h / 2))
    if h - 2 * r > 0.05:
        parts.append(tbox(xc - w / 2, xc + w / 2, y0, y1, zc - h / 2 + r, zc + h / 2 - r))
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = xc + sx * (w / 2 - r), zc + sz * (h / 2 - r)
            parts.append(tcyl((cx, y0, cz), (cx, y1, cz), r))
    return tunion(parts)


def add_base_bodies(comp, tbodies, name):
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    for tb in tbodies:
        comp.bRepBodies.add(tb, bf)
    bf.finishEdit()
    bf.name = name
    return [bf.bodies.item(i) for i in range(bf.bodies.count)]


def combine(comp, target, tools, op, name=None):
    ci = comp.features.combineFeatures.createInput(target, coll(tools))
    ci.operation = op
    ci.isKeepToolBodies = False
    f = comp.features.combineFeatures.add(ci)
    if name:
        f.name = name
    return f.bodies.item(0) if f.bodies.count else target


def new_comp(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ.component


def main():
    global _app, _tbm
    _app = adsk.core.Application.get()
    _tbm = adsk.fusion.TemporaryBRepManager.get()
    doc = _app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(_app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    root = design.rootComponent

    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation

    d = derived(P)
    H = d['H']; A = d['A']; B = d['B']; X1 = d['CAV_X1']
    OUT = outer_outline(d)
    CAV = rrect(d['CAV_W'], d['CAV_L'], d['CAV_R'])
    sk_in = rrect(d['CAV_W'] - 2 * (d['FIT'] + d['SKIRT_T']), d['CAV_L'] - 2 * (d['FIT'] + d['SKIRT_T']),
                  max(0.3, d['CAV_R'] - d['FIT'] - d['SKIRT_T']))
    sk_out = rrect(d['CAV_W'] - 2 * d['FIT'], d['CAV_L'] - 2 * d['FIT'], d['CAV_R'] - d['FIT'])

    # ======================= ON KABUK =======================
    c = new_comp(root, 'On_Kabuk')
    sk = new_sketch(c, 'Dis_Profil', [OUT])
    body = extrude(c, profiles(sk), d['Z_SPLIT'], H - d['Z_SPLIT'], NEW, name='Govde').bodies.item(0)
    body.name = 'On_Kabuk'
    chamfer_outer_loop(c, body, H, d['EDGE_FRONT'], 'On_Kenar_Pah')

    # yukseltilmis ekran cercevesi
    WIN = rrect(d['WIN_W'], d['WIN_H'], d['WIN_R'], 0, d['WIN_DY'])
    bz_out = rrect(d['WIN_W'] + 2 * d['BEZEL_W'], d['WIN_H'] + 2 * d['BEZEL_W'], d['WIN_R'] + d['BEZEL_W'], 0, d['WIN_DY'])
    s = new_sketch(c, 'Ekran_Cercevesi', [bz_out, WIN])
    bez = extrude(c, profiles(s, 2), H - 0.01, d['BEZEL_H'] + 0.01, NEW, name='Cerceve').bodies.item(0)
    try:
        chamfer_outer_loop(c, bez, d['H_TOT'], d['BEZEL_CH'])
    except Exception:
        pass
    body = combine(c, body, [bez], JOIN, 'Cerceve_Birlestir')

    # buton korumalari
    gy = d['BTN_FLANGE'] / 2 + 1.0 + d['GUARD_W'] / 2
    s = new_sketch(c, 'Buton_Korumalari', [rect_segs(A - 0.5, A + d['GUARD_OUT'], d['SW_Y'] + sy * gy - d['GUARD_W'] / 2,
                                                     d['SW_Y'] + sy * gy + d['GUARD_W'] / 2) for sy in (-1, 1)])
    body = extrude(c, profiles(s), d['SW_Z'] - 3.5, 7.0, JOIN, body, 'Buton_Korumalari').bodies.item(0)

    # anahtarlik tirnagi
    lug_hole = [('A', (d['LUG_HOLE'] / 2, B + d['LUG_UP']), (0, B + d['LUG_UP'] + d['LUG_HOLE'] / 2),
                 (-d['LUG_HOLE'] / 2, B + d['LUG_UP'])),
                ('A', (-d['LUG_HOLE'] / 2, B + d['LUG_UP']), (0, B + d['LUG_UP'] - d['LUG_HOLE'] / 2),
                 (d['LUG_HOLE'] / 2, B + d['LUG_UP']))]
    skl = new_sketch(c, 'Halka_Tirnagi', [lug_outline(d), lug_hole])
    lz0 = H / 2 - d['LUG_T'] / 2
    lug = extrude(c, profiles(skl, 2), lz0, d['LUG_T'], NEW, name='Halka').bodies.item(0)
    try:
        chamfer_outer_loop(c, lug, lz0 + d['LUG_T'], 0.8)
        chamfer_outer_loop(c, lug, lz0, 0.8)
    except Exception:
        pass
    body = combine(c, body, [lug], JOIN, 'Halka_Birlestir')

    # ic bosluklar
    s = new_sketch(c, 'Alt_Bosluk', [CAV])
    body = extrude(c, profiles(s), d['Z_SPLIT'] - 0.1, d['Z_D0'] - d['Z_SPLIT'] + 0.1, CUT, body, 'Alt_Bosluk').bodies.item(0)
    s = new_sketch(c, 'Ekran_Cebi', [rrect(d['POCK_W'], d['POCK_L'], 0.6)])
    body = extrude(c, profiles(s), d['Z_D0'] - 0.01, H - d['LIP'] - d['Z_D0'] + 0.01, CUT, body, 'Ekran_Cebi').bodies.item(0)
    s = new_sketch(c, 'Ekran_Penceresi', [WIN])
    body = extrude(c, profiles(s), H - d['LIP'] - 0.1, d['LIP'] + d['BEZEL_H'] + 1.0, CUT, body, 'Ekran_Penceresi').bodies.item(0)
    # ekran konumlama pimleri: montaj deliklerine giren pim + PCB'ye basan pul (camin disinda kalir)
    pz0 = d['Z_GLASS0']
    pegs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * d['DH_X'], sy * d['DH_Y']
            pegs.append(tcyl((px, py, pz0), (px, py, H - d['LIP'] + 0.05), d['PAD_D'] / 2))
            pegs.append(tcyl((px, py, pz0 - d['PEG_L']), (px, py, pz0 + 0.05), d['PEG_D'] / 2))
    tb = add_base_bodies(c, [tunion(pegs[i:i + 2]) for i in range(0, len(pegs), 2)], 'Ekran_Pimleri')
    body = combine(c, body, tb, JOIN, 'Ekran_Pimleri')
    s = new_sketch(c, 'Rutbe_Seridi', [chevron(d, d['CHEV_Y'] + k * d['CHEV_PITCH']) for k in range(3)])
    body = extrude(c, profiles(s), H - d['CHEV_D'], 1.0, CUT, body, 'Rutbe_Seridi').bodies.item(0)
    gz0, gz1 = d['Z_SPLIT'] + 1.5, H - d['EDGE_FRONT'] - 0.8
    grips = []
    for k in range(d['GRIP_N']):
        yc = d['GRIP_Y'] + (k - (d['GRIP_N'] - 1) / 2) * d['GRIP_PITCH']
        grips.append(rect_segs(A - d['GRIP_D'], A + 1, yc - d['GRIP_W'] / 2, yc + d['GRIP_W'] / 2))
        grips.append(rect_segs(-A - 1, -A + d['GRIP_D'], yc - d['GRIP_W'] / 2, yc + d['GRIP_W'] / 2))
    s = new_sketch(c, 'Tutus_Kanallari', grips)
    body = extrude(c, profiles(s), gz0, gz1 - gz0, CUT, body, 'Tutus_Kanallari').bodies.item(0)
    s = new_sketch(c, 'Kilit_Kanali', [rrect(d['CAV_W'] + 2 * d['GROOVE'], d['CAV_L'] + 2 * d['GROOVE'],
                                              d['CAV_R'] + d['GROOVE']), CAV])
    body = extrude(c, profiles(s, 2), d['Z_SPLIT'] + 1.05, 1.1, CUT, body, 'Kilit_Kanali').bodies.item(0)

    # yan delikler (buton, USB-C, acma tirnagi)
    yb = -B
    tools = [
        tcyl((X1 - 0.5, d['SW_Y'], d['SW_Z']), (A + 1, d['SW_Y'], d['SW_Z']), d['BTN_HOLE'] / 2),
        trrect_y(yb - 1, yb + d['WALL_END'] + 0.5, d['XIAO_X'], d['USB_Z'], d['USB_W'], d['USB_H'], 1.7),
        trrect_y(yb - 1, yb + d['WALL_END'] - d['USB_REC_WALL'], d['XIAO_X'], d['USB_Z'], d['USB_REC_W'], d['USB_REC_H'], 3.0),
        tbox(-A - 1, -A + 1.2, -4, 4, d['Z_SPLIT'] - 0.7, d['Z_SPLIT'] + 0.7),
    ]
    tb = add_base_bodies(c, tools, 'Yan_Delik_Takimlari')
    body = combine(c, body, tb, CUT, 'Buton_USB_Delikleri')
    body.name = 'On_Kabuk'

    # ======================= ARKA KAPAK =======================
    c2 = new_comp(root, 'Arka_Kapak')
    sk = new_sketch(c2, 'Dis_Profil', [OUT])
    lid = extrude(c2, profiles(sk), 0, d['Z_SPLIT'], NEW, name='Kapak').bodies.item(0)
    lid.name = 'Arka_Kapak'
    chamfer_outer_loop(c2, lid, 0.0, d['EDGE_BACK'], 'Arka_Kenar_Pah')
    s = new_sketch(c2, 'Pil_Cebi', [sk_in])
    lid = extrude(c2, profiles(s), d['PLATE'], d['Z_SPLIT'] - d['PLATE'] + 0.5, CUT, lid, 'Pil_Cebi').bodies.item(0)
    s = new_sketch(c2, 'Etek', [sk_out, sk_in])
    lid = extrude(c2, profiles(s, 2), d['Z_SPLIT'], d['SKIRT_H'], JOIN, lid, 'Gecme_Etegi').bodies.item(0)
    s = new_sketch(c2, 'Etek_Buton_Kesigi', [rect_segs(X1 - 3.0, X1 + 1, d['SW_Y'] - 4, d['SW_Y'] + 4)])
    lid = extrude(c2, profiles(s), d['Z_SPLIT'], d['SKIRT_H'] + 0.5, CUT, lid, 'Etek_Buton_Kesigi').bodies.item(0)
    xo = X1 - d['FIT']
    bumps = []
    for yc in (-8, 8):
        bumps.append(rect_segs(xo - 0.2, xo + d['BUMP'], yc - 3, yc + 3))
        bumps.append(rect_segs(-xo - d['BUMP'], -xo + 0.2, yc - 3, yc + 3))
    s = new_sketch(c2, 'Kilit_Cikintilari', bumps)
    lid = extrude(c2, profiles(s), d['Z_SPLIT'] + 1.2, 0.8, JOIN, lid, 'Kilit_Cikintilari').bodies.item(0)
    sw_base_x = X1 - d['BTN_FLANGE_T'] - d['SW_H']
    xy0 = d['CAV_Y0'] + 1.3
    s = new_sketch(c2, 'Buton_Dayama', [rect_segs(sw_base_x - 1.5, sw_base_x, d['SW_Y'] - 3.5, d['SW_Y'] + 3.5)])
    lid = extrude(c2, profiles(s), d['PLATE'] - 0.05, d['Z_D0'] - 0.2 - d['PLATE'] + 0.05, JOIN, lid, 'Buton_Dayama').bodies.item(0)
    posts = [rect_segs(xc - 1.2, xc + 1.2, xy0, xy0 + 2.4) for xc in (d['XIAO_X'] - 6.8, d['XIAO_X'] + 6.2)]
    s = new_sketch(c2, 'XIAO_Ayaklari', posts)
    lid = extrude(c2, profiles(s), d['PLATE'] - 0.05, d['Z_E0'] - d['PLATE'] + 0.05, JOIN, lid, 'XIAO_Ayaklari').bodies.item(0)
    tb = add_base_bodies(c2, [tbox(-A - 1, -A + 1.2, -4, 4, d['Z_SPLIT'] - 0.7, d['Z_SPLIT'] + 0.7)], 'Acma_Tirnagi')
    lid = combine(c2, lid, tb, CUT, 'Acma_Tirnagi')
    lid.name = 'Arka_Kapak'

    # ======================= BUTON BASLIGI =======================
    c3 = new_comp(root, 'Buton_Basligi')
    fx0 = X1 - d['BTN_FLANGE_T']
    capb = tunion([tcyl((fx0, d['SW_Y'], d['SW_Z']), (X1, d['SW_Y'], d['SW_Z']), d['BTN_FLANGE'] / 2),
                   tcyl((X1 - 0.01, d['SW_Y'], d['SW_Z']), (A + d['BTN_OUT'], d['SW_Y'], d['SW_Z']), d['BTN_SHAFT'] / 2)])
    add_base_bodies(c3, [capb], 'Buton_Basligi')[0].name = 'Buton_Basligi'

    # ======================= REFERANS PARCALAR =======================
    c4 = new_comp(root, 'Referans_Parcalar (baskiya gitmez)')
    cy0 = d['CAV_Y0']; xx = d['XIAO_X']
    gy1 = d['DISP_L'] / 2 - d['GLASS_TOP_GAP']
    my0 = cy0 + d['XIAO_L'] + 0.4
    refs = [
        ('Ekran_PCB', tbox(-d['DISP_W'] / 2, d['DISP_W'] / 2, -d['DISP_L'] / 2, d['DISP_L'] / 2, d['Z_PCB0'], d['Z_GLASS0'])),
        ('Ekran_Cam', tbox(-d['GLASS_W'] / 2, d['GLASS_W'] / 2, gy1 - d['GLASS_L'], gy1, d['Z_GLASS0'], d['Z_GLASS1'])),
        ('XIAO_ESP32C3', tunion([tbox(xx - d['XIAO_W'] / 2, xx + d['XIAO_W'] / 2, cy0, cy0 + d['XIAO_L'], d['Z_E0'], d['Z_E0'] + d['XIAO_PCB'] + 2.0),
                                 tbox(xx - 4.5, xx + 4.5, cy0 - 0.3, cy0 + 7.3, d['Z_E0'] + d['XIAO_PCB'], d['Z_E0'] + d['XIAO_T'])])),
        ('MPU6050', tbox(-d['MPU_W'] / 2, d['MPU_W'] / 2, my0, my0 + d['MPU_L'], d['Z_E0'], d['Z_E0'] + d['MPU_T'])),
        ('Pil_603035', tbox(-d['BAT_W'] / 2, d['BAT_W'] / 2, -cy0 - 1.35 - d['BAT_L'], -cy0 - 1.35, d['Z_BAT0'] + 0.05, d['Z_BAT1'])),
        ('Tact_6x6', tunion([tbox(sw_base_x, sw_base_x + 3.5, d['SW_Y'] - 3, d['SW_Y'] + 3, d['SW_Z'] - 3, d['SW_Z'] + 3),
                             tcyl((sw_base_x + 3.5, d['SW_Y'], d['SW_Z']), (sw_base_x + d['SW_H'], d['SW_Y'], d['SW_Z']), 1.75)])),
    ]
    rb = add_base_bodies(c4, [r[1] for r in refs], 'Referanslar')
    for b, (nm, _) in zip(rb, refs):
        b.name = nm
        try:
            b.opacity = 0.55
        except Exception:
            pass

    try:
        _app.activeViewport.fit()
    except Exception:
        pass
    return d


OUT_DIR = r'C:\Users\abdul\OneDrive\Desktop\Projects\Keychains\Tasarımlar\ErkoKey'


def _view(vp, eye, target, up, path):
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.cameraType = adsk.core.CameraTypes.PerspectiveCameraType
    cam.eye = adsk.core.Point3D.create(*eye)
    cam.target = adsk.core.Point3D.create(*target)
    cam.upVector = adsk.core.Vector3D.create(*up)
    vp.camera = cam
    vp.fit()
    adsk.doEvents()
    vp.refresh()
    vp.saveAsImageFile(path, 1600, 1200)


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        d = main()
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        occ = {o.component.name: o for o in root.occurrences}
        vp = app.activeViewport
        try:
            vp.visualStyle = adsk.core.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
        except Exception:
            pass
        import os
        # STL
        em = design.exportManager
        for cname, fname in (('On_Kabuk', 'on_kabuk.stl'), ('Arka_Kapak', 'arka_kapak.stl'), ('Buton_Basligi', 'buton_basligi.stl')):
            comp = occ[cname].component
            body = comp.bRepBodies.item(comp.bRepBodies.count - 1)
            o = em.createSTLExportOptions(body, os.path.join(OUT_DIR, fname))
            o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            em.execute(o)
        try:
            em.execute(em.createSTEPExportOptions(os.path.join(OUT_DIR, 'tactical_anahtarlik_v2_asm.step'), root))
        except Exception:
            pass
        ref = [o for n, o in occ.items() if n.startswith('Referans')][0]
        ref.isLightBulbOn = False
        # gorunusler (cm)
        _view(vp, (5, -9, 9), (0, 0, 0.8), (0, 0, 1), os.path.join(OUT_DIR, 'v2_on_izometrik.png'))
        _view(vp, (0, 0, 15), (0, 0, 0.8), (0, 1, 0), os.path.join(OUT_DIR, 'v2_on_gorunus.png'))
        _view(vp, (-6, 8, -8), (0, 0, 0.8), (0, 0, 1), os.path.join(OUT_DIR, 'v2_arka_izometrik.png'))
        # ic yerlesim: on kabuk gizli, referans parcalar acik
        occ['On_Kabuk'].isLightBulbOn = False
        ref.isLightBulbOn = True
        _view(vp, (4, -7, 10), (0, 0, 0.8), (0, 0, 1), os.path.join(OUT_DIR, 'v2_ic_yerlesim.png'))
        occ['On_Kabuk'].isLightBulbOn = True
        ref.isLightBulbOn = False
        _view(vp, (5, -9, 9), (0, 0, 0.8), (0, 0, 1), os.path.join(OUT_DIR, 'v2_son.png'))
        ui.messageBox('ErkoKey v2 hazir: %.1f x %.1f x %.1f mm\nSTL, STEP ve PNG dosyalari ErkoKey klasorune kaydedildi.'
                      % (2 * d['A'], 2 * d['B'], d['H_TOT']))
    except Exception:
        if ui:
            ui.messageBox('Hata:\n{}'.format(traceback.format_exc()))
