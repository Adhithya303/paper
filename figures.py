from analysis_audit import *
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':8,'font.family':'Arial'})
def canvas(h):
 f,a=plt.subplots(figsize=(3.37,h));a.set(xlim=(0,1),ylim=(0,1));a.axis('off');return f,a
navy='#18354b';green='#006c68';red='#9b401b'
def box(a,x,y,t,c=navy):
 a.text(x,y,t,ha='center',va='center',color='white',bbox=dict(boxstyle='round,pad=.4',fc=c,ec='none'))
def arrow(a,x,y,x1,y1):
 a.annotate('',(x1,y1),(x,y),arrowprops=dict(arrowstyle='->',color=navy))
def save(f,i):
 f.subplots_adjust(0,0,1,1);f.savefig('audit/fig%d.png'%i,dpi=360)
f,a=canvas(1.85)
box(a,.5,.9,'Query and indexed passages')
for x,t in zip([.16,.5,.84],['Dual BM25\nE2-dual','Dense search\nE3','Identifier\nI2']):
 arrow(a,.5,.81,x,.66);box(a,x,.53,t,green);arrow(a,x,.41,.5,.24)
box(a,.5,.14,'RRF (k = 20)  →  ranked passages')
save(f,1)
f,a=canvas(1.42)
for y,q in zip([.83,.36],['q0631','q0672']):
 a.text(.03,y,qs[q]['query'],weight='bold',color=navy,va='center')
 for x,s,t in zip([.17,.5,.83],['E2-dual',pair,full],['BM25 dual','Pair','E6']):
  box(a,x,y-.195,t+'   '+str(rank(q,s)),green if s==full else navy)
save(f,2)
f,a=plt.subplots(figsize=(3.37,1.95))
a.axvline(0,color='0.5',lw=.8)
rows=list(csv.DictReader(open(w/'c9_bootstrap_cis.csv')))
for i,k in enumerate(['20','60']):
 for j,sl in enumerate(['Q-control','Q-paraphrase','Q-exact','Q-partial','IDQ_pooled']):
  row=next(z for z in rows if z['slice']==sl and z['comparison'].endswith(k))
  x,l,h=[float(row[t]) for t in ['diff','ci_low','ci_high']]
  a.errorbar(x,j+.13-i*.26,xerr=[[x-l],[h-x]],fmt=['o','s'][i],ms=3,capsize=2,color=[green,red][i],label='k = '+k if j==0 else None)
a.set_yticks(range(5),['Control','Paraphrase','Exact','Partial','Pooled IDQ']);a.set_xlim(-.31,.38);a.set_xticks([-.3,-.15,0,.15,.3]);a.spines[['top','right','left']].set_visible(False);a.legend(frameon=False,loc='upper left',fontsize=7);f.subplots_adjust(.25,.16,.98,.97);f.savefig('audit/fig3.png',dpi=360)
