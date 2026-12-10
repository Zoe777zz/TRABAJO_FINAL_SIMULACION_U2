"""Figuras reproducibles para el informe (requiere matplotlib/numpy en equipo que genere PDF)."""
import json
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'graficas'
r=json.loads((ROOT/'resultados'/'resumen.json').read_text())
a=r['escenarios'];col='#2761aa';teal='#1c9b91';muted='#667588';gold='#e5a049'
plt.rcParams.update({'font.family':'DejaVu Sans','figure.facecolor':'white','axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#294158','text.color':'#23354a','xtick.color':'#53647a','ytick.color':'#53647a','font.size':9,'savefig.dpi':190})

fig,ax=plt.subplots(figsize=(8.5,3.6));labs=[f"{i*0.1:.1f}–{(i+1)*0.1:.1f}" for i in range(10)];chi=r['chi_cuadrado'];xx=np.arange(10)
ax.bar(xx,chi['observados'],color=col,width=.68,label='Observada');ax.plot(xx,[1000]*10,color=gold,lw=2,marker='o',label='Esperada (1.000)')
ax.set_xticks(xx,labs,rotation=35);ax.set_ylabel('Frecuencia');ax.set_xlabel('Intervalos de U (0, 1)');ax.legend(frameon=False,ncol=2,loc='upper right');ax.set_title('LCG · 10.000 uniformes · Chi-cuadrado = 7,52',loc='left',fontweight='bold')
ax.grid(axis='y',alpha=.12);fig.tight_layout();fig.savefig(OUT/'figura_chi.png',bbox_inches='tight');plt.close(fig)

fig,ax=plt.subplots(figsize=(8.5,3.9));x=np.arange(len(a));cost=[v['costo_anual'] for v in a]
ax.bar(x,cost,color=[teal if v['s']==60 else '#7fa4d7' for v in a],width=.65)
ax.errorbar(x,cost,yerr=[[v['costo_anual']-v['ic_inf'] for v in a],[v['ic_sup']-v['costo_anual'] for v in a]],fmt='none',ecolor='#24476d',elinewidth=1.5,capsize=3)
ax.set_xticks(x,[f"({q['s']},{q['S']})" for q in a],rotation=30,ha='right');ax.set_ylabel('Unidades monetarias / año');ax.set_ylim(0, max(cost) * 1.15)
ax.grid(axis='y',alpha=.15);ax.set_title('Costo anual medio e IC 95 % por configuración',loc='left',fontweight='bold');fig.tight_layout();fig.savefig(OUT/'figura_costos.png',bbox_inches='tight');plt.close(fig)

fig,ax=plt.subplots(figsize=(8.5,3.9));bottom=np.zeros(len(a));
for campo,nombre,color in [('costo_pedidos','Pedidos','#3975c7'),('costo_almacen','Almacenamiento','#36a69c'),('costo_no_atendido','Ventas no atendidas','#e2a049'),('costo_vencimiento','Vencimiento','#cc8290')]:
 vals=np.array([v[campo] for v in a]);ax.bar(x,vals,bottom=bottom,label=nombre,color=color,width=.67);bottom+=vals
ax.set_xticks(x,[f"{q['s']}/{q['S']}" for q in a]);ax.set_ylabel('Unidades monetarias / año');ax.legend(loc='upper left',frameon=False,ncol=2,fontsize=8);ax.set_title('Descomposición del costo anual',loc='left',fontweight='bold');ax.grid(axis='y',alpha=.13);fig.tight_layout();fig.savefig(OUT/'figura_componentes.png',bbox_inches='tight');plt.close(fig)

fig,ax=plt.subplots(figsize=(8.5,3.6));pct=[v['demanda_atendida_pct'] for v in a];ax.plot(x,pct,marker='o',lw=2.6,color=col);ax.set_xticks(x,[f"{q['s']}/{q['S']}" for q in a]);ax.set_ylabel('% demanda atendida');ax.set_ylim(94,100.4);ax.grid(alpha=.18);ax.set_title('Disponibilidad: demanda atendida por configuración',loc='left',fontweight='bold');fig.tight_layout();fig.savefig(OUT/'figura_disponibilidad.png',bbox_inches='tight');plt.close(fig)

serie=list(csv.DictReader((ROOT/'resultados'/'detalle_365_dias.csv').open(encoding='utf8'))); xx=[int(v['dia']) for v in serie]; yy=[int(v['inventario']) for v in serie]
fig,ax=plt.subplots(figsize=(8.9,3.35))
ax.plot(xx,yy,color=col,lw=2.1,label='Inventario al cierre')
ax.fill_between(xx,yy,0,color='#86b7e6',alpha=.23)
ax.axhline(60,ls='--',color=gold,lw=1.5,label='Nivel s = 60')
ax.set_xlim(1,365);ax.set_ylim(0,max(yy)*1.14)
ax.set_xlabel('Día simulado');ax.set_ylabel('Unidades disponibles')
ax.set_title('Existencias diarias · configuración (60, 110)',loc='left',fontweight='bold')
ax.legend(frameon=False,loc='upper right');ax.grid(alpha=.14)
fig.tight_layout();fig.savefig(OUT/'figura_inventario_2d.png',bbox_inches='tight');plt.close(fig)

fig,ax=plt.subplots(figsize=(11,2.1));ax.set_xlim(0,11);ax.set_ylim(0,2);ax.axis('off')
labels=['Retirar\nvencidos','Recibir\npedidos','Generar\ndemanda','Despachar\nFEFO','Revisar\n(s, S)','Calcular\ncostos'];xs=[.05,1.94,3.83,5.72,7.61,9.5]
for i,(x0,label) in enumerate(zip(xs,labels)):
 color='#e9f2ff' if i%2==0 else '#e4f8f3'
 patch=FancyBboxPatch((x0,.53),1.43,.93,boxstyle='round,pad=.08,rounding_size=.16',facecolor=color,edgecolor='#96b8df' if i%2==0 else '#84cabe',linewidth=1.1)
 ax.add_patch(patch);ax.text(x0+.715,.99,label,ha='center',va='center',fontweight='bold',fontsize=10)
 if i<5:ax.add_patch(FancyArrowPatch((x0+1.58,.98),(xs[i+1]-.1,.98),arrowstyle='-|>',mutation_scale=14,color='#6382a4',lw=1.5))
fig.savefig(OUT/'figura_flujo.png',bbox_inches='tight',dpi=200);plt.close(fig)
print('Creadas:',len(list(OUT.glob('figura_*.png'))),'figuras')
