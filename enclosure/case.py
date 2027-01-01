"""Run with FreeCAD Python. Optional first argument: KiCad STEP in default coordinates."""
import sys, os
import FreeCAD as App, Part, MeshPart
V=App.Vector
# mm, KiCad X, Y centred on board, Z=0 at PCB underside
def box(x,X,y,Y,z,Z):
    return Part.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def shell(z,Z):
    s=box(99.55,149,-22,22,z,Z)
    return s.makeFillet(1.9,[e for e in s.Edges if e.BoundBox.ZLength>1])
def side(x,X,a,b,z,Z,d):
    return box(x,X,*sorted((d*a,d*b)),z,Z)
base=shell(-5,10).cut(box(98,151,-20,20,-3,11))
lid=shell(16.05,18)
# End walls, with downward open slots in lid
for x,X,ports in [(99.55,101.55,[(-15.95,-1.83,15.45)]),
                  (147,149,[(-17.35,-.43,10.1)])]:
    sill=box(x,X,-20,20,-3,0)
    end=box(x,X,-19.72,19.72,.22,16.1)
    if x == 99.55:
        # Wide PCB tongue below the narrower J3 shell, with a continuous sill.
        end=end.cut(box(x-1,X+1,3.55,16.70,0,2.25))
        end=end.cut(box(x-1,X+1,4.82,15.42,0,6.25))
    for a,b,h in ports:
        cutter=box(x-1,X+1,a,b,-1.35,h)
        sill=sill.cut(cutter)
        end=end.cut(cutter)
    base=base.fuse(sill)
    lid=lid.fuse(end)
# Short stops on straight board edges
for x,X,a,b in [(101.55,104.99,-1,3),(101.55,104.99,-17.1,-15.8),
                (143.93,147,1,4),(143.93,147,13,16)]:
    base=base.fuse(box(x,X,a,b,-3,2.3))
for d in (-1,1):
    lid=lid.fuse(shell(10,16.1).common(side(98,151,20,23,9,17,d)))
    for x in (108,140.5):
        base=base.fuse(side(x-1.55,x+1.55,16.05,20,-3,0,d))
        base=base.fuse(side(x-1.55,x+1.55,18.15,20,0,1.65,d))
        lid=lid.fuse(side(x-1.35,x+1.35,16.12,19.45,1.95,16.1,d))
    for x in (116,133):
        base=base.cut(side(x-3.95,x+3.95,19,23,2.5,5.72,d))
        # Inverted for printing. Both tooth slopes build without support.
        profile=[(18.35,16.1),(19.65,16.1),(19.65,5.75),(20.55,5.05),
                 (20.55,4.65),(19.45,3.2),(18.35,3.2)]
        pts=[V(x-3.45,d*y,z) for y,z in profile]
        lid=lid.fuse(Part.Face(Part.makePolygon(pts+pts[:1])).extrude(V(6.9,0,0)))
# Header access and power LED
for x,y in [(121.4374,1.016),(129.844,7.62)]:
    lid=lid.cut(box(x-3.75,x+3.75,y-2.45,y+2.45,15,19))
# Integral opaque sight tube, open at both ends. Prints vertically with lid inverted.
led_axis=V(128.9812,2.9718,3.75)
lid=lid.fuse(Part.makeCylinder(1.9,12.55,led_axis))
lid=lid.cut(Part.makeCylinder(1.1,15,led_axis-V(0,0,.1)))
def label(s,x,y,h):
    global lid
    font=os.getenv('CASE_FONT','/System/Library/Fonts/Supplemental/Arial Bold.ttf')
    letters=Part.makeWireString(s,os.path.dirname(font)+'/',os.path.basename(font),h)
    shapes=[Part.makeFace(w,'Part::FaceMakerBullseye').extrude(V(0,0,1)) for w in letters if w]
    word=Part.makeCompound(shapes)
    word.translate(V(x,y,17.58)-word.BoundBox.Center+V(0,0,.5))
    lid=lid.cut(word)
label('CTRL',129.84,12.7,3)
label('5V',121.4374,5.75,3)
# J2 polarity below the slot, aligned with the two pin centres
for x in (120.1674,122.7074):
    lid=lid.cut(box(x-.87,x+.87,-3.35,-2.85,17.58,19))
lid=lid.cut(box(122.4574,122.9574,-3.97,-2.23,17.58,19))
label('USB POWER',124.3,-6.7,3.1)
label('SWITCH',124.3,-12.1,3.1)
for y,n in [(10.1,3),(-8.9,4)]:
    for i in range(n):
        yy=y+(i-(n-1)/2)*3.2
        for x in (106.6,141.95):
            slot=box(x-3.65,x+3.65,yy-.8,yy+.8,15,19)
            lid=lid.cut(slot.makeFillet(.79,[e for e in slot.Edges if e.BoundBox.ZLength>2]))
base,lid=base.removeSplitter(),lid.removeSplitter()
def check(a,b):
    overlap=a.common(b).Volume
    print('Overlap mm3',overlap,flush=True)
    assert overlap<1e-5
check(base,lid)
if len(sys.argv)>1:
    pcb=Part.read(sys.argv[1])
    pcb.translate(V(0,95.25,0))
    for part in (base,lid):
        for solid in pcb.Solids:
            if solid.BoundBox.intersect(part.BoundBox):
                if part.common(solid).Volume>1e-5:
                    print('Collision',solid.BoundBox,flush=True)
                    check(part,solid)
    print('Checked',len(pcb.Solids),'PCB solids',flush=True)
Part.makeCompound([base,lid]).exportStep('case.step')
for name,s in [('base',base),('lid',lid)]:
    assert s.isValid() and len(s.Solids)==1
    if name=='lid': s.rotate(V(),V(1,0,0),180)
    s.translate(-V(s.BoundBox.XMin,s.BoundBox.YMin,s.BoundBox.ZMin))
    m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.035,AngularDeflection=.15,Relative=False)
    print(name,s.Volume,m.isSolid(),m.CountFacets)
    assert m.isSolid()
    m.write(name+'.stl')
