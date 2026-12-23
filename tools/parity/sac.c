/* sac.c: sa.py's simulated annealing in C (the same accounting: kzpart.py's _kz_anneal st() with KZB7AUTO).
   Input: the flat file kzsa.py writes from a KZJSON dump.  Usage: sac FLAT SEED ITERS T0 LAM START|- OUT
   Prints the best legal cut; writes "label bank" lines to OUT. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define MX 4096
static int N,E,D,K,NS,T,KZRES46,KZRES7,KZLIM,SEGLIM,FIXTOT,B7RES,MARG;
static int usz[MX],pin[MX],seg0[MX],us[MX]; static char nm[MX][64];
static int ea[MX],eb[MX]; static double ew[MX];
static int dsz[MX],dfix[MX],dal[MX],dpa[MX],dnu[MX],*dus[MX];
static int ku[MX],kt[MX],kn[MX],ktu[MX];
static int adjn[MX],*adjv[MX]; static double *adjw[MX];
static unsigned long long rs=88172645463325252ULL;
static unsigned rnd(void){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return (unsigned)(rs>>11);}
static double frnd(void){return (rnd()&0xFFFFFF)/16777216.0;}
static int pok(int u,int s){int p=pin[u];return p==0||(p==3?s==3:s!=3);}
static int th[4][MX],tsn[4][4];
static long state(void){
  int code[4]={0},f[4],fx=0,room,s,i,j;
  for(i=0;i<N;i++) code[us[i]]+=usz[i];
  memcpy(f,code,sizeof f);
  for(i=0;i<D;i++){
    if(!dfix[i]&&dnu[i]>0){ s=us[dus[i][0]]; for(j=1;j<dnu[i];j++) if(us[dus[i][j]]!=s){s=-1;break;}
      if(s>=0&&s!=3){ int pad=dal[i]?((dpa[i]-(0xC000+f[s]))&255):0;
        if(f[s]+pad+dsz[i]<SEGLIM-KZRES46){f[s]+=pad+dsz[i];continue;} } }
    fx+=dsz[i]; }
  room=FIXTOT-fx-B7RES; if(room<0) room=0;
  memset(th,0,sizeof th); memset(tsn,0,sizeof tsn);
  for(i=0;i<K;i++){ s=us[ku[i]]; int t2=us[ktu[i]]; if(t2!=s){th[s][kt[i]]+=kn[i]; tsn[s][t2]=1;} }
  long over=0;
  for(s=0;s<NS;s++){ int full=f[s],res=s<3?KZRES46:KZRES7-room;
    for(j=0;j<T;j++) if(th[s][j]) full+=th[s][j]==1?3:5;
    for(j=0;j<4;j++) full+=8*tsn[s][j];
    if(code[s]>KZLIM-res) over+=code[s]-(KZLIM-res);
    if(full+MARG>16384-64-res) over+=full+MARG-(16384-64-res); }
  if(fx+B7RES>FIXTOT) over+=fx+B7RES-FIXTOT;
  return over; }
static double cut(void){double c=0;for(int i=0;i<E;i++) if(us[ea[i]]!=us[eb[i]]) c+=ew[i];return c;}
static double dcut(int u,int s){double d=0;int cu=us[u];for(int k=0;k<adjn[u];k++){int v=adjv[u][k];if(us[v]==cu)d+=adjw[u][k];else if(us[v]==s)d-=adjw[u][k];}return d;}
int main(int ac,char**av){
  if(ac<8){fprintf(stderr,"usage: sac FLAT SEED ITERS T0 LAM START|- OUT\n");return 1;}
  FILE*fp=fopen(av[1],"r"); int i,j;
  fscanf(fp,"%d %d %d %d %d %d %d %d %d %d %d %d %d",&N,&E,&D,&K,&NS,&T,&KZRES46,&KZRES7,&KZLIM,&SEGLIM,&FIXTOT,&B7RES,&MARG);
  for(i=0;i<N;i++) fscanf(fp,"%63s %d %d %d",nm[i],&usz[i],&pin[i],&seg0[i]);
  for(i=0;i<E;i++) fscanf(fp,"%d %d %lf",&ea[i],&eb[i],&ew[i]);
  for(i=0;i<D;i++){ fscanf(fp,"%d %d %d %d %d",&dsz[i],&dfix[i],&dal[i],&dpa[i],&dnu[i]); dus[i]=malloc(sizeof(int)*(dnu[i]+1)); for(j=0;j<dnu[i];j++) fscanf(fp,"%d",&dus[i][j]); }
  for(i=0;i<K;i++) fscanf(fp,"%d %d %d %d",&ku[i],&ktu[i],&kt[i],&kn[i]);
  fclose(fp);
  for(i=0;i<N;i++){adjv[i]=malloc(sizeof(int)*(E+1));adjw[i]=malloc(sizeof(double)*(E+1));}
  for(i=0;i<E;i++){int a=ea[i],b=eb[i];adjv[a][adjn[a]]=b;adjw[a][adjn[a]++]=ew[i];adjv[b][adjn[b]]=a;adjw[b][adjn[b]++]=ew[i];}
  int seed=atoi(av[2]); long IT=atol(av[3]); double T0=atof(av[4]),T1=0.02,LAM=atof(av[5]);
  rs^=(unsigned long long)seed*0x9E3779B97F4A7C15ULL; for(i=0;i<10;i++) rnd();
  for(i=0;i<N;i++) us[i]=seg0[i];
  if(strcmp(av[6],"-")){ FILE*g=fopen(av[6],"r"); char l[64]; int s; while(fscanf(g,"%63s %d",l,&s)==2) for(i=0;i<N;i++) if(!strcmp(nm[i],l)) us[i]=s; fclose(g); }
  for(i=0;i<N;i++) if(!pok(i,us[i])) us[i]=pin[i]==3?3:0;
  int mov[MX],nm_=0; for(i=0;i<N;i++) if(usz[i]>0||adjn[i]) mov[nm_++]=i;
  long ov=state(); double c=cut(),e=c+LAM*ov,best=1e18; static int bus[MX];
  if(ov==0){best=c;memcpy(bus,us,sizeof(int)*N);}
  for(long it=0;it<IT;it++){
    double Tt=T0*pow(T1/T0,(double)it/IT);
    int u=mov[rnd()%nm_],ch[4],nc=0,s;
    for(s=0;s<NS;s++) if(s!=us[u]&&pok(u,s)) ch[nc++]=s;
    if(!nc) continue;
    s=ch[rnd()%nc]; int o0=us[u],v=-1;
    double d=dcut(u,s); us[u]=s;
    if(frnd()<0.35){ int w=mov[rnd()%nm_]; if(us[w]==s&&pok(w,o0)&&w!=u){ d+=dcut(w,o0); us[w]=o0; v=w; } }
    if(d>0&&ov==0&&frnd()>=exp(-d/Tt)){ us[u]=o0; if(v>=0) us[v]=s; continue; }
    long ov2=state(); double e2=c+d+LAM*ov2;
    if(e2<=e||frnd()<exp((e-e2)/Tt)){ e=e2;c+=d;ov=ov2; if(ov==0&&c<best-1e-9){best=c;memcpy(bus,us,sizeof(int)*N);} }
    else { us[u]=o0; if(v>=0) us[v]=s; }
  }
  if(best>1e17){printf("no legal layout\n");return 2;}
  memcpy(us,bus,sizeof(int)*N);
  printf("cut %.3f\n",cut());
  FILE*o=fopen(av[7],"w"); for(i=0;i<N;i++) fprintf(o,"%s %d\n",nm[i],us[i]); fclose(o);
  return 0; }
