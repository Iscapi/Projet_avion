import sys; sys.path.insert(0,'.')
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import mirage50 as m
fig, ax = plt.subplots(figsize=(13,8.5))
xs=np.linspace(0,671,300)
w=np.array([m.fuse_w(x)/2 for x in xs])
ax.fill_between(xs,-w,w,color='#dfe6ef',zorder=1); ax.plot(xs,w,'k',lw=.8); ax.plot(xs,-w,'k',lw=.8)
ys=np.linspace(-250,250,3)
for s in (1,-1):
    ax.plot([m.le_x(0),m.le_x(250)],[0,s*250],'k',lw=1)
    ax.plot([m.le_x(250),657],[s*250,s*250],'k',lw=1)
    yy=np.linspace(0,250,50); ax.fill_betweenx(s*yy,[m.le_x(y) for y in yy],657,color='#eef2f7',zorder=0)
    ax.add_patch(Rectangle((621,min(s*45,s*236)),36,191,fc='#ffd9a8',ec='#c77700',zorder=2))
ax.plot([657,657],[-250,250],'k',lw=1)
def r(x0,x1,yc,dy,fc,ec,label=None,ls='-',z=4):
    ax.add_patch(Rectangle((x0,yc-dy/2),x1-x0,dy,fc=fc,ec=ec,ls=ls,lw=1.2,zorder=z))
    if label: ax.text((x0+x1)/2,yc,label,ha='center',va='center',fontsize=7,zorder=5)
r(60,89,0,20,'#cde','#456','ESP32\nnRF')
r(98,123,0,22,'#cde','#456','ESC')
r(190,247,0,31,'#d8f0d0','#3a7','Batterie 3S\n850 mAh')
# nose gear
ax.plot([150-51,150],[0,0],color='#555',lw=2.5,zorder=3); ax.plot(150,0,'ko',ms=4,zorder=6)
r(153,175,0,12,'#4a90d9','#123','S1',z=6)
ax.annotate('train avant\n(rentre vers l\'avant)',(140,0),(60,-80),fontsize=8,arrowprops=dict(arrowstyle='->',lw=.7))
for s in (1,-1):
    # main gear
    ax.plot([426,444],[s*48,s*48],color='#555',lw=2.5,zorder=3)
    ax.add_patch(Circle((435,s*95.6),11,fc='none',ec='#777',ls=':',zorder=3))
    ax.plot([435,435],[s*48,s*95.6],color='#999',lw=1.5,ls='--',zorder=3)
    r(395,418,s*66,22,'#4a90d9','#123','S'+('2' if s>0 else '3'),z=6)
    ax.plot([419,424],[s*62,s*50],color='#c00',lw=1.8,zorder=7)
    # elevon servo current / proposed
    r(500,523,s*79,22,'none','#999',None,ls='--',z=3)
    r(500,523,s*110,22,'#4a90d9','#123','S'+('4' if s>0 else '5'),z=6)
    ax.plot([523,621],[s*110,s*110],color='#c00',lw=1.8,zorder=7)
    ax.plot(623,s*110,'s',color='#c00',ms=5,zorder=7)
ax.text(511,79-17,'v3 : y = 79',ha='center',fontsize=7,color='#777')
ax.annotate('tringle Ø1 ≈ 100 mm\nguignol sous l\'élevon',(570,110),(560,175),fontsize=8,arrowprops=dict(arrowstyle='->',lw=.7))
ax.annotate('roue rentrée (puits)',(435,-107),(300,-170),fontsize=8,arrowprops=dict(arrowstyle='->',lw=.7))
ax.annotate('servo tourné de 90° :\naxe vers l\'arrière, tringle courte\nvers un levier sur l\'axe de pivot',(421,58),(250,120),fontsize=8,arrowprops=dict(arrowstyle='->',lw=.7))
for x,c,l in ((398,'#d00','CG 398'),(434,'#06c','foyer 434')):
    ax.axvline(x,color=c,lw=1,ls='-.',zorder=8); ax.text(x+2,205,l,color=c,fontsize=8)
ax.text(5,240,'Vue de dessus — Mirage 50 v3, placement des servos proposé (cotes en mm, x depuis le nez)',fontsize=10,weight='bold')
ax.text(5,-245,'Bleu : servos 5 g (S1 train avant, S2/S3 train principal, S4/S5 élevons). Rouge : tringles. Pointillés gris : position v3 des servos d\'élevons.',fontsize=8)
ax.set_xlim(0,720); ax.set_ylim(-255,258); ax.set_aspect('equal')
ax.set_xticks(range(0,701,50)); ax.grid(alpha=.2); ax.set_yticks([-250,-110,-66,0,66,110,250])
plt.tight_layout(); plt.savefig('../docs/img/servos_vue_dessus.png',dpi=130)
