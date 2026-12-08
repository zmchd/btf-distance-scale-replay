
import json
from math import log10
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

root = Path(__file__).resolve().parent
data = json.loads((root/"expected_cross_source.json").read_text(encoding="utf-8"))
mv, fx = data["mvtec"], data["real3d"]
width, height = 620, 300
c = Canvas(str(root/"Figure_5_cross_source.pdf"), pagesize=(width, height), invariant=1)
ink, muted, grid = map(HexColor, ("#202b36", "#52616b", "#dce3e8"))
blue, orange = map(HexColor, ("#166181", "#a35422"))

def text(x,y,s,size=10,bold=False,color=ink):
    c.setFillColor(color)
    c.setFont("Helvetica-Bold" if bold else "Helvetica",size)
    c.drawString(x,y,s)

def middle(x,y,s,size=9):
    c.setFillColor(ink)
    c.setFont("Helvetica",size)
    c.drawCentredString(x,y,s)

def axis(x0,x1,y0,y1,lo,hi,ticks):
    def x(v):
        return x0+(log10(v)-lo)/(hi-lo)*(x1-x0)
    c.setStrokeColor(grid)
    c.setLineWidth(.5)
    for val,label in ticks:
        xx=x(val)
        c.line(xx,y0,xx,y1)
        middle(xx,y0-16,label)
    c.setStrokeColor(ink)
    c.line(x0,y0,x1,y0)
    return x

text(15,273,"A  Scale of the recorded distances",12,True)
text(326,273,"B  Reversal rate on a matched scale grid",12,True)
xl=axis(94,292,54,246,-4.25,-1.5,[(1e-4,"0.0001"),(1e-3,"0.001"),(1e-2,"0.01")])
for i,(cat,record) in enumerate(sorted(mv["positions"].items())):
    y=232-i*18
    text(15,y-3,cat.replace("_"," "),10)
    c.setFillColor(blue)
    c.circle(xl(record["q"]),y,3.1,stroke=0,fill=1)
xx=xl(fx["overall"]["q"])
c.setStrokeColor(orange)
c.setDash(3,2)
c.line(xx,54,xx,246)
c.setDash()
text(205,249,"Real3D-AD fixture",8,True,orange)
middle(192,14,"Category median gap / sqrt(3)")
xr=axis(361,598,54,246,-4,0,[(1e-4,"0.0001"),(1e-3,"0.001"),(1e-2,"0.01"),(1e-1,"0.1"),(1,"1")])
def yp(v):
    return 54+192*v/12
for y in (0,3,6,9,12):
    c.setStrokeColor(grid if y else ink)
    c.line(361,yp(y),598,yp(y))
    text(337,yp(y)-3,str(y),9)
c.setStrokeColor(ink)
c.line(361,54,361,246)
c.saveState()
c.translate(325,111)
c.rotate(90)
text(0,0,"Reversal rate (%)",9)
c.restoreState()
for obj,color,label,marker,y in [
    (mv,blue,"MVTec 3D-AD","circle",238),
    (fx,orange,"Real3D-AD fixture","square",224),
]:
    c.setLineWidth(1.4)
    c.setStrokeColor(color)
    c.setFillColor(color)
    coords=[(xr(r["q"]),yp(100*r["reversals"]/r["all_pairs"])) for r in obj["curve"]]
    for a,b in zip(coords,coords[1:]):
        c.line(*a,*b)
    for xk,yk in coords:
        if marker=="circle":
            c.circle(xk,yk,3,stroke=0,fill=1)
        else:
            c.rect(xk-2.6,yk-2.6,5.2,5.2,stroke=0,fill=1)
    c.line(371,y,387,y)
    text(393,y-3,label,8.7,color=color)
middle(480,14,"Target category median gap / sqrt(3)")
c.showPage()
c.save()

