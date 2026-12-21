/* cpce: headless CPC harness for the Elite port: replays a BBC reference trace, compares state */
#define CHIPS_IMPL
#include "chips/chips_common.h"
#include "chips/z80.h"
#include "chips/ay38910.h"
#include "chips/i8255.h"
#include "chips/mc6845.h"
#include "chips/am40010.h"
#include "chips/upd765.h"
#include "chips/kbd.h"
#include "chips/clk.h"
#include "chips/mem.h"
#include "chips/fdd.h"
#include "chips/fdd_cpc.h"
#include "systems/cpc.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <CommonCrypto/CommonDigest.h>

static cpc_t cpc;
#ifdef AGENT
#include "player.h"
#include "keyq.h"
#include "elite_ver.h"
static player_io_t aio; static uint8_t aview[0x8000]; static uint8_t akey[256]; static int aval[4]={0x8000,0x8000,0x8000,0x8000};
static uint64_t anext=0; static FILE *aev,*asn,*asc; static int amode=0; static long aminutes=0;
static void a_key(int code,int down){ akey[code&255]=down; }
/* The player's keys, as cplayer/keyq.c (holds and taps land KEYQ_DELAY frames on, in order, taps one at a time), except
   that a tap's frames, down and up, count only when the game read the keyboard (RDKEY) during them (unless AGATE=0).
   The player times its taps (press(): 3 frames down, 4 up) for a game that reads the keyboard more often than that, as the
   BBC does where it waits for keys; where the port is slower than the BBC a tap could start and end between two reads and
   be lost: the long-range chart takes 620 ms of one main-loop iteration (229 ms on the BBC), so the F pressed after it
   was never seen, and the name typed next (MT26) went to the chart as stray keys. Gated, a tap is down for 3 frames of
   reads and up for 4, as on the BBC: TT217 sees it go up, then down. (If the game reads nothing for 100 frames the frames
   count anyway, so the player can never wait for ever.) What RDKEY saw is what events.txt records: the BBC replays it */
#define CQN 64
#define CQM (CQN-1)
static struct { uint32_t due; uint8_t kind,n,down,up,m,c[16]; } cq[CQN];
static struct { uint8_t code,down,up,m,code2; } ctap[CQN];   /* (code2: a second key down with it, 0xFF none: the monkey's SHIFT) */
static uint8_t cqh,cqt,cth,ctt,chold[16],cnhold,cdown[16]; static int cphase=-1,cleft;
static int adeathkey=0;   /* (DEATHKEY=1: a_env) */
static int agate=1; static long ardk=0, ardk_seen=0; static int anopoll=0;
static uint8_t cq_monkey;    /* (set while the monkey queues its taps: theirs don't count in the player's taps_done) */
static void cq_reset(void){ cqh=cqt=cth=ctt=cnhold=0; cphase=-1; memset(cdown,0,sizeof cdown); }
static void cq_push(uint32_t frame,int kind,const uint8_t*c,int n,int down,int up){
    uint32_t due=frame+KEYQ_DELAY;
    if(cqh!=cqt&&(int32_t)(cq[(cqt-1)&CQM].due-due)>0) due=cq[(cqt-1)&CQM].due;
    if(((cqt+1)&CQM)==cqh) return;
    cq[cqt].due=due; cq[cqt].kind=(uint8_t)kind; cq[cqt].n=(uint8_t)(n>16?16:n); cq[cqt].down=(uint8_t)down; cq[cqt].up=(uint8_t)up; cq[cqt].m=cq_monkey;
    memcpy(cq[cqt].c,c,cq[cqt].n); cqt=(cqt+1)&CQM; }
static int cq_step(uint32_t frame,int counts){
    int done=0;
    while(cqh!=cqt&&(int32_t)(cq[cqh].due-frame)<=0){
        if(cq[cqh].kind==0){ cnhold=cq[cqh].n; memcpy(chold,cq[cqh].c,cnhold); }
        else if(((ctt+1)&CQM)!=cth){ ctap[ctt].code=cq[cqh].c[0]; ctap[ctt].down=cq[cqh].down; ctap[ctt].up=cq[cqh].up; ctap[ctt].m=cq[cqh].m; ctap[ctt].code2=cq[cqh].n>1?cq[cqh].c[1]:0xFF; ctt=(ctt+1)&CQM; }
        cqh=(cqh+1)&CQM; }
    uint8_t want[16]={0};
    /* (while the monkey's tap is next the player's held keys are let go: RDKEY sees only the highest key down, KL, so with the
       player holding fire and SPACE through a fight, the monkey's DELETE never ended its pause: hung for good) */
    if(!(cth!=ctt&&ctap[cth].m)) for(int i=0;i<cnhold;i++) want[(chold[i]&127)>>3]|=(uint8_t)(1u<<(chold[i]&7));
    /* DEATHKEY=1: '?' (slow down, 0x68) held through DEATH's debris loop (the player's dying(): not docked, space view, MCNT
       held at 255, LASCT counting): M% in the loop takes DELTA 0 down to 255, 254 ... (lz_qm's DELTA >= z path, s00036) */
    if(adeathkey&&g_ev.id&&!aview[g_ev.A_QQ12]&&!aview[g_ev.A_QQ11]&&aview[g_ev.A_MCNT]==0xFF&&aview[g_ev.A_LASCT]) want[0x68>>3]|=(uint8_t)(1u<<(0x68&7));
    if(cth!=ctt){
        if(cphase<0){ cphase=0; cleft=ctap[cth].down; counts=0; }     /* (the frame before it went down doesn't count) */
        if(counts&&--cleft<=0){
            if(cphase==0){ cphase=1; cleft=ctap[cth].up<1?1:ctap[cth].up; }
            else { if(!ctap[cth].m) done++; cth=(cth+1)&CQM; cphase=-1; } }
        if(cphase==0){ want[(ctap[cth].code&127)>>3]|=(uint8_t)(1u<<(ctap[cth].code&7)); if(ctap[cth].code2!=0xFF) want[(ctap[cth].code2&127)>>3]|=(uint8_t)(1u<<(ctap[cth].code2&7)); }
        else if(cphase<0&&cth!=ctt){ cphase=0; cleft=ctap[cth].down; want[(ctap[cth].code&127)>>3]|=(uint8_t)(1u<<(ctap[cth].code&7)); if(ctap[cth].code2!=0xFF) want[(ctap[cth].code2&127)>>3]|=(uint8_t)(1u<<(ctap[cth].code2&7)); } }
    for(int c=0;c<128;c++){ int w=(want[c>>3]>>(c&7))&1; if(w!=((cdown[c>>3]>>(c&7))&1)){ a_key(c,w); cdown[c>>3]^=(uint8_t)(1u<<(c&7)); } }
    return done; }
/* (the queue keeps its own frame count, aqf: while the monkey's docked scripts run the player is parked, its frames stopped) */
static uint32_t aqf; static int aparked;
static void a_hold(void*c,const uint8_t*k,int n){ cq_push(aqf,0,k,n,0,0); }
static void a_tap(void*c,uint8_t k,int d,int u){ cq_push(aqf,1,&k,1,d,u); }
static void a_an(void*c,int ch,uint16_t v){ if(ch<4) aval[ch]=v; }
static void a_log(void*c,int l,const char*s){ if(getenv("ALOG")&&l<=atoi(getenv("ALOG"))) fprintf(stderr,"[%d] %s\n",l,s); }
static void a_note(void*c,const char*s){ if(aev) fprintf(aev,"# %s\n",s); }
/* A disc command (zdos, tools/ovr.d/11_disc.py) runs with interrupts off for most of a second (the motor-on wait,
   seeks, sector transfers). The raster interrupt chain (rt.asm: six interrupts a frame, vsync -> zirq1 -> kz2n2..4 ->
   zirq5 -> kzirqc) loses all but one of them and slips: the CRTC can be left in the dashboard setting (R4=14, R7=10:
   120-line frames, 2*52+16) with kzirqc waiting for an interrupt inside vsync, which never comes again, so DL is never
   set and the game hangs in WSCAN (the DELAY after a save). A port bug, not the harness's; so that agent sessions can go
   on, in AGENT mode with DISCFIX=1 the harness redoes what zstart does when the disc code switches the motor off
   (zmotoff: every way out of zdos, just before its EI): the boot CRTC frame (R4=38 R6=24 R7=34, 312 lines) and the chain
   at kzirqc, which then finds the next vsync and goes on as usual. Only the vsync timing changes: game state doesn't
   depend on it (WSCAN only waits). The game now resynchronises itself (rt.asm zirqrs: after 8 interrupts without vsync
   kzirqc restores the boot frame), so this workaround is off by default: DISCFIX=1 turns it on */
/* REPLAY=events.txt (with AGENT=iters AOUT=dir): no player; the keys, DKS5 answers and joystick values recorded by an agent
   session are fed back at the same reads, so a session replays deterministically on another build (tools/replay.sh) */
static void shot(const char *path);
static bool stopped; static int iter; static FILE *arep=0; static char arl[1024];
static const char *a_next(int t){ while(fgets(arl,sizeof arl,arep)){ if(arl[0]=='#') continue; if(arl[0]==t) return arl+1;
        fprintf(stderr,"REPLAY: event mismatch: want %c got %s",t,arl); stopped=true; return 0; }
    fprintf(stderr,"REPLAY: events ended\n"); if(getenv("SHOTEND")) shot(getenv("SHOTEND")); stopped=true; return 0; }
/* The player's options, as cplayer/run_sim.c reads them (README "Running it headless"), for session variety:
   CURIOUS=1, FAIR=1 (FAIRHANDS=1), NOMISSION=1, NOPOD=1, NAME=cmdr (what it saves as), LOAD=cmdr (loaded from the data
   disc when first docked), SAVE=0, JOYSTICK=0 (keys only), SHOW=0, CP=name=v,... (fight parameters), SHOPORDER=n,...,
   and the curious steering numbers (curious_env). Harness knobs: SKEW=n (the player starts n frames late: other
   random numbers, another career), AJIT=seed (each player frame 20 ms +-10%, pseudo-random: other key timings).
   Whatever the player does, the BBC replays exactly what the game read (events.txt) */
extern int g_curious, g_fair, g_no_missions, g_no_pod, g_save, g_joystick, g_show, g_shop_order[]; extern char g_name[8], g_load_name[8];
extern void curious_env(void); extern int combat_set_param(const char *name, double v);
extern int g_sunview, g_sv_look, g_dockcomp;     /* (emu/agent.patch) */
extern int g_crash, g_crashn, g_sunscoop, g_mine, g_cargoscoop;
static uint32_t ajit=0; static long askew=0; static uint32_t amonkey=0; static int amonkp=4, amdisc=0, amkeys=0, amequip=0, amdock=0, amfly=0;
static void a_env(void){
    const char *e;
    if((e=getenv("CURIOUS"))) g_curious=atoi(e);
    if((e=getenv("FAIR"))&&atoi(e)) g_fair=3;
    if((e=getenv("FAIRHANDS"))&&atoi(e)) g_fair|=24;
    if((e=getenv("NOMISSION"))) g_no_missions=atoi(e);
    if((e=getenv("NOPOD"))) g_no_pod=atoi(e);
    if((e=getenv("SAVE"))) g_save=atoi(e);
    if((e=getenv("JOYSTICK"))) g_joystick=atoi(e);
    if((e=getenv("SHOW"))) g_show=atoi(e);
    if((e=getenv("NAME"))) snprintf(g_name,8,"%s",e);
    if((e=getenv("LOAD"))) strncpy(g_load_name,e,7);
    if((e=getenv("SUNVIEW"))) g_sunview=atoi(e);
    if((e=getenv("SVLOOK"))) g_sv_look=atoi(e);
    if((e=getenv("DOCKCOMP"))) g_dockcomp=atoi(e);
    /* (emu/agent.patch, 1 December) CRASH=planet|sun|station|bump|all or a mask (1 2 4 8), CRASHN=n (every n'th arrival),
       SUNSCOOP=1, MINE=1, CARGOSCOOP=1; the harness's own: DEATHKEY=1 (below) */
    if((e=getenv("CRASH"))){ g_crash=strstr(e,"all")?15:atoi(e); if(strstr(e,"planet")) g_crash|=1; if(strstr(e,"sun")) g_crash|=2;
        if(strstr(e,"station")) g_crash|=4; if(strstr(e,"bump")) g_crash|=8; }
    if((e=getenv("CRASHN"))) g_crashn=atoi(e);
    if((e=getenv("SUNSCOOP"))) g_sunscoop=atoi(e);
    if((e=getenv("MINE"))) g_mine=atoi(e);
    if((e=getenv("CARGOSCOOP"))) g_cargoscoop=atoi(e);
    if((e=getenv("DEATHKEY"))) adeathkey=atoi(e);
    curious_env();
    if((e=getenv("SHOPORDER"))){ int order[16],n=0,used[16]={0};
        for(const char*q=e;*q&&n<10;){ order[n]=atoi(q); if(order[n]>=0&&order[n]<10) used[order[n]]=1; n++; while(*q&&*q!=',') q++; if(*q) q++; }
        for(int i=0;i<10;i++) if(!used[i]) order[n++]=i;
        for(int i=0;i<10;i++) g_shop_order[i]=order[i]; }
    if((e=getenv("CP"))){ char *cp=strdup(e),*tok,*sv; for(tok=strtok_r(cp,",",&sv);tok;tok=strtok_r(NULL,",",&sv)){ char*eq=strchr(tok,'='); if(!eq) continue; *eq=0; if(!combat_set_param(tok,atof(eq+1))) fprintf(stderr,"CP: unknown %s\n",tok); } }
    if((e=getenv("SKEW"))) askew=atol(e);
    if((e=getenv("AJIT"))) ajit=(uint32_t)atol(e)*2654435761u|1;
    if((e=getenv("MDISC"))) amdisc=atoi(e);
    if((e=getenv("MKEYS"))) amkeys=atoi(e);
    if((e=getenv("MEQUIP"))) amequip=atoi(e);
    if((e=getenv("MDOCK"))) amdock=atoi(e);
    if((e=getenv("MFLY"))) amfly=atoi(e);
    if((e=getenv("MONKEY"))){ amonkey=(uint32_t)atol(e)*2246822519u|1; const char*c=strchr(e,':'); if(c) amonkp=atoi(c+1); }
    fprintf(stderr,"agent: curious %d fair %d nomission %d nopod %d save %d joystick %d name %s load %s skew %ld ajit %u\n",g_curious,g_fair,g_no_missions,g_no_pod,g_save,g_joystick,g_name,g_load_name,askew,ajit);
}
/* MONKEY=seed[:permille]: keys the player never presses, for coverage: now and then (permille a frame, default 4),
   when the player has no tap queued, a few taps chosen for where the game is. Docked, only on a Status screen the
   player has left alone for 2 s (so never inside one of its key sequences): a screen it seldom visits (f6 data on
   system, f9 inventory, f4/f5 the charts, with a cursor move, D or O there) and back to Status (f8). In flight: a
   side or rear view and back (f1-f3 ... f0), ECM, missile target/unarm, the docking computer (C), the in-system
   jump (J), the energy bomb (TAB), a pause and unpause (COPY ... DELETE), the galactic hyperdrive (CTRL-H: CTRL
   reads as down at DKS5 while the monkey's H is down), and very rarely the escape pod (ESCAPE).
   Noted in events.txt ("monkey"). The BBC replays what the game read, as always.
   MDISC=1, MEQUIP=1, MKEYS=1 (with MONKEY): docked scripts (the disc menu's other paths; Equip Ship; the screens with
   SHIFT-cursor) that park the player while they run (below); MKEYS also adds Q S and the volume keys inside the pause */
static uint32_t mrand(void){ amonkey^=amonkey<<13; amonkey^=amonkey>>17; amonkey^=amonkey<<5; return amonkey; }
static void m_tap(uint8_t k,int up){ cq_monkey=1; cq_push(aqf,1,&k,1,3,up); cq_monkey=0; }
static void m_tap2(uint8_t k,uint8_t k2,int up){ uint8_t c[2]={k,k2}; cq_monkey=1; cq_push(aqf,1,c,2,3,up); cq_monkey=0; }
static void a_monkey(void){
    static int idle=0;
    if(!amonkey) return;
    if(cqh!=cqt||cth!=ctt){ idle=0; return; }
    idle++;
    /* (MDISC, MEQUIP: their scripts three times a docking, on Status with nothing queued, whatever the permille: the player never
       leaves Status alone for the 2 s the other docked taps wait for. The player is parked (no frames) until they're done,
       so none of its waits runs out; they end on Status, where it was) */
    static int dsess=0;
    uint8_t q12=aview[0x87], q11=aview[0x81], k=0, k2=0;
    if(!q12) dsess=0;
    { static int lsys=-1; int sy=g_ev.id?(aview[g_ev.A_QQ0]<<8|aview[g_ev.A_QQ1]):0; if(sy!=lsys){ lsys=sy; dsess=0; } }   /* (and again where a load put us: Teorge, the mission systems) */
    /* (ships about, not junk: FRIN slots 2-11 in use, past JUNK's count. MFLY's flight scripts come five times as often
       then: in combat) */
    int ships=0; if(g_ev.id){ for(int i=2;i<12;i++) if(aview[g_ev.A_FRIN+i]) ships++; ships-=aview[g_ev.A_JUNK]; }
    int dfire=q12&&q11==8&&(amdisc||amequip||amkeys||amdock)&&dsess<3&&idle>=2;
    if(!dfire&&(int)(mrand()%1000)>=amonkp*(amfly&&!q12&&ships>0?5:1)) return;
    if(q12){
        if(dfire){ dsess++; idle=0; aparked=1; }
        else if(q11!=8||idle<100) return;
        int dw=dfire?(int)(mrand()%4):-1;                                   /* (which: disc, equip, screens, MDOCK's; as enabled) */
        if(dfire){ int t=0; for(;t<4;t++,dw=(dw+1)%4) if((dw==0&&amdisc)||(dw==1&&amequip)||(dw==2&&amkeys)||(dw==3&&amdock)) break; }
        if(dw==0){                        /* MDISC=1: the disc menu's other paths */
            static const uint8_t ds[7][24]={{0x13,0x55},                    /* 5 N: default commander? no (YESNO) */
                {0x11,0x24,0x62,0x34},                                      /* 3, drive 7 (none), a key, 6: out */
                {0x12,0x26,0x34},                                           /* 4, drive 9 (none), 6 */
                {0x30,0x61,0x61,0x49,0x27,0x62,0x34},                      /* 1 ZZ RETURN 0: File not found, a key, 6 */
                {0x13,0x44},                                                /* 5 Y: JAMESON (DFAULT: out of the menu) */
                {0x31,0x65,0x46,0xFE,0xFE,0x49,0x27},                      /* 2 MK?? RETURN 0: saved under a new name (a new
                                                                               directory entry; ten and more of them) */
                {0x31,0x59,0x41,0x64,0x59,0x59,0x59,0x10,0x61,0x59,0x33,0x55,0x59,0x56,0xFE,0x49,0x27}};
                                                                            /* 2, DELETE on the empty line, AB DELETE x3 (one past
                                                                               empty), QZ DELETE R N DELETE L ?: QRL? RETURN 0 */
            static const uint8_t al[36]={0x41,0x64,0x52,0x32,0x22,0x43,0x53,0x54,0x25,0x45,0x46,0x56,0x65,0x55,0x36,0x37,0x10,0x33,
                0x51,0x23,0x35,0x63,0x21,0x42,0x44,0x61,0x27,0x30,0x31,0x11,0x12,0x13,0x34,0x24,0x15,0x26};   /* A-Z 0-9 */
            static int nname=0;
            int j=mrand()%7; if(amdisc>1) j=(amdisc-2)%7; k=0x47; m_tap(k,40);   /* @ (MDISC=2-8: always script 0-6) */
            int nn=nname++, fe=0;
            for(int i=0;i<24&&ds[j][i];i++){ uint8_t c=ds[j][i];
                if(c==0xFE) c=al[fe++==0&&ds[j][i+1]==0xFE?(nn/36)%36:nn%36];      /* (the name's counter, one or two characters) */
                m_tap(c,i==0?16:20); }
            m_tap(0x76,8);
            if(aev) fprintf(aev,"# {\"monkey\": \"disc%d\", \"view\": %d, \"docked\": %d}\n",j,q11,q12);
            return; }
        if(dw==3){                        /* MDOCK=1: more docked keys */
            static const uint8_t qn[4]={0x10,0x10,0x42,0x61};                /* QQXZ: no such system */
            int w=mrand()%7;
            if(w==0){ m_tap(0x54,60); }                                      /* H docked (dockEd) */
            else if(w==1){ int avl=0; if(g_ev.id) for(int i=0;i<17;i++) if(aview[g_ev.A_AVL+i]) avl++;   /* f1, 999 RETURN (Quantity?), */
                m_tap(0x71,40); m_tap(0x26,12); m_tap(0x26,12); m_tap(0x26,12); m_tap(0x49,30); m_tap(0x49,20);   /* RETURN: none; */
                for(int i=1;i<avl;i++) m_tap(0x49,16); }                      /* RETURN for the rest */
            else if(w==2){ int held=0; if(g_ev.id) for(int i=0;i<17;i++) if(aview[g_ev.A_QQ20+i]) held++;
                if(held){ m_tap(0x72,40); m_tap(0x26,12); m_tap(0x26,12); m_tap(0x26,12); m_tap(0x49,30);   /* f2, 999 RETURN (ITEM?), */
                    for(int i=0;i<held;i++) m_tap(0x55,16); } }               /* N for each held */
            else if(w==3||w==4){ static const uint8_t cur[4]={0x19,0x79,0x39,0x29};   /* a chart, SHIFT-cursor to an edge, then a corner, O */
                int c1=mrand()%4, c2=(c1<2?2:0)+mrand()%2;
                m_tap(w==3?0x14:0x74,40); for(int i=0;i<24;i++) m_tap2(cur[c1],0x00,4); for(int i=0;i<24;i++) m_tap2(cur[c2],0x00,4);
                m_tap(0x36,20); }
            else if(w==5){ m_tap(0x14,40); m_tap(0x43,16); for(int i=0;i<4;i++) m_tap(qn[i],12); m_tap(0x49,40); }   /* f4 F QQXZ RETURN: not found */
            else { m_tap(0x75,150); }                                       /* f6 docked: Data on System for here (PDESC: Teorge, the mission systems) */
            m_tap(0x76,8);
            if(aev) fprintf(aev,"# {\"monkey\": \"dock%d\", \"view\": %d, \"docked\": %d}\n",w,q11,q12);
            return; }
        if(dw==1){                                                 /* MEQUIP=1: Equip Ship, any item, any view */
            static const uint8_t dg[10]={0x27,0x30,0x31,0x11,0x12,0x13,0x34,0x24,0x15,0x26};   /* 0-9 */
            int it=1+mrand()%14, v=mrand()%4; k=0x73; m_tap(k,60);          /* f3 */
            if(it>=10) m_tap(dg[1],8);
            m_tap(dg[it%10],8); m_tap(0x49,40);                             /* the number, RETURN */
            if(it==5||it==6||it==13||it==14) m_tap(dg[v],40);               /* a laser (typed n is item n-1: pulse 5, beam 6, military 13, mining 14): which view; a missed one leaves qv waiting for good */
            m_tap(0x49,30);                                                 /* RETURN: out (or a key after a message) */
            m_tap(0x76,8);
            if(aev) fprintf(aev,"# {\"monkey\": \"equip%d.%d\", \"view\": %d, \"docked\": %d}\n",it,v,q11,q12);
            return; }
        static const uint8_t dock[]={0x75,0x77,0x14,0x74,0x75,0x77};        /* f6 f9 f4 f5 */
        static const uint8_t chart[]={0x19,0x79,0x39,0x29,0x32,0x36};      /* cursor, D, O */
        k=dock[mrand()%sizeof dock];
        m_tap(k,40);
        if(k==0x14||k==0x74){ k2=chart[mrand()%sizeof chart];
            if(amkeys&&k2!=0x32&&k2!=0x36&&mrand()%2){ m_tap2(k2,0x00,20); k2|=0x80; } else m_tap(k2,40); }   /* MKEYS: SHIFT-cursor (TT17's speedup) */
        m_tap(0x76,8);                                                      /* f8: Status again */
    } else if(q11==0&&amfly&&mrand()%2){   /* MFLY=1: flight scripts. A screen (the charts, Status, the market, Data, Inventory)
                                               for 2-8 s, then the front view (the planet's MVS5 with QQ11 not 0); H on a chart and
                                               stay there through the countdown and the arrival; chart, H, f0 mid-countdown; the
                                               energy bomb then a view; the docking computer then P; F in a pause */
        static const uint8_t scr[]={0x14,0x74,0x76,0x16,0x75,0x77};
        int w=mrand()%8;
        if(w<4){ k=scr[mrand()%sizeof scr]; m_tap(k,100+mrand()%300); m_tap(0x20,4); }
        else if(w==4){ k=0x74; m_tap(k,30); m_tap(0x54,900); m_tap(0x20,4); }
        else if(w==5){ k=0x14; m_tap(k,30); m_tap(0x54,150); m_tap(0x20,4); }
        else if(w==6){ k=0x60; m_tap(k,4); m_tap(0x72,40); m_tap(0x20,4); }
        else { k=0x52; m_tap(k,30); m_tap(0x37,10); if(mrand()%2){ m_tap(0x69,20); m_tap(0x43,30); m_tap(0x59,4); } }
    } else if(q11==0){
        static const uint8_t fly[]={0x71,0x72,0x73,0x22,0x23,0x35,0x52,0x45,0x60,0x69,0x71,0x72,0x73,0x22,0x23,0x54};  /* 0x54: CTRL-H */
        k=fly[mrand()%sizeof fly]; if(mrand()%300==0) k=0x70;
        if(k>=0x71&&k<=0x73){ m_tap(k,60); m_tap(0x20,4); }                  /* a view, then the front view */
        else if(k==0x69){ m_tap(k,50);                                       /* pause, unpause */
            if(amkeys){ static const uint8_t pp[3][2]={{0x10,0x51},{0x67,0x66},{0x66,0x67}};   /* MKEYS: in the pause, Q S (sound off, on), */
                int n=1+mrand()%3; for(int i=0;i<n;i++){ int j=mrand()%3; m_tap(pp[j][0],20); m_tap(pp[j][1],20); } }   /* . , or , . (volume; not B, the Bitstik: FREEZE toggles it on every pass the key is down, so an odd number of times) */
            m_tap(0x59,4); }
        else m_tap(k,4);
    } else return;
    if(aev) fprintf(aev,"# {\"monkey\": \"%02x\", \"view\": %d, \"docked\": %d}\n",k,q11,q12);
}
static uint16_t A_ZMOTOFF, A_ZIRQJ, A_KZIRQC, A_GSTASH; static int discfix=0; static long ndisc=0;
static void crtc_w(int r,int v){ uint64_t p=MC6845_CS; MC6845_SET_DATA(p,r); mc6845_iorq(&cpc.crtc,p); p=MC6845_CS|MC6845_RS; MC6845_SET_DATA(p,v); mc6845_iorq(&cpc.crtc,p); }
#endif
static unsigned symval(const char *out,const char *name){ char p[700],ln[256]; snprintf(p,sizeof p,"%selite.sym",out); FILE*f=fopen(p,"r"); unsigned v=0;
    if(!f) return 0; size_t n=strlen(name);
    while(fgets(ln,sizeof ln,f)) if(!strncmp(ln,name,n)&&ln[n]==':'){ char*q=strstr(ln,"0x"); if(q) v=strtoul(q,0,16); break; }
    fclose(f); return v; }
static int invchk=0;
/* SP ranges a stack trick may use with interrupts disabled (build/out/spok.txt from link.py's SPOK) */
static unsigned spok_lo[16],spok_hi[16]; static int nspok=0;
static int spok(unsigned sp,int iff1){ if(iff1) return 0; for(int i=0;i<nspok;i++) if(sp>=spok_lo[i]&&sp<=spok_hi[i]) return 1; return 0; }
static uint64_t shotpend=0;
/* STOCK=1: a stock CPC 6128 (docs/BANKING.md): 128K, banks 4-7 only, the gate array's real configurations. The run
   stops (STOCK ...) on a RAM configuration with page bits (the 512K expansion), on C2 or C7 (C0 only at boot, before
   the first switch), on a code fetch from &4000-&7FFF outside the row-31 thunk holes while a screen bank (1 or 3) is
   there, and on a code fetch from &C000+ while bank 3 is there (C4-C6).  Segment k of the link is then bank 4+k
   (at &4000 in C4-C6, k = 0-2) or bank 7 (at &C000 in C1/C3, k = 3): profile keys, hooks and lmap use that k.
   Off by default (the 512K layout: segment k at &C000 with page bits k). */
static int stock=0, stockboot=1; static uint32_t *bankw;
/* the link segment whose code is at address a in the configuration in force, or -1 (fixed RAM, a screen) */
static int segat(uint16_t a);
static long trace=0;
static int wcode=0; static unsigned A_XX21;
static int scrbad=0;
static int cmpfrom=-1, cmpon=0; static int wlog=-1; static unsigned A_ZXL; static long nzxlhi=0;
static bool stopped=false;
static uint64_t ticks=0;
static const char *OUT, *REF;
/* hooks */
enum {H_NONE,H_RDK,H_DKS5,H_NOISE,H_LL5,H_MLOOP,H_TT100,H_QU5,H_BAY,H_MT26,H_TRACE,H_JOY0,H_JOY1};
static uint8_t hookfix[65536];           /* below C000 */
static uint8_t hookseg[8][0x10000];      /* per link segment, by address */
static uint16_t A_SOPR,A_IKNS_seg; static int IKNSpage; static uint16_t A_IKNS; static uint16_t ALT_RET;
static uint16_t reg_z[16],reg_b[16],reg_n[16]; static char reg_name[16][8]; static int nreg;
static uint8_t *excl;
static FILE *evf,*snf,*scf;
static int iter=0, maxit=1000000, armPatch=0, tt100=0;
static uint8_t snapbuf[65536];
static int snaplen;
static uint8_t *symdump;
static uint64_t lastTT=0; static int lastTTiter=-1; static uint64_t flightTicks=0; static int flightIters=0;
static uint64_t itTick[2];
static uint16_t A_XX0hook; static uint16_t A_GSTASH_H;
static int verbose=0;
static uint64_t cyc_hook_last=0;
/* memory read as CPU */
static inline uint8_t mrd(uint16_t a){ return mem_rd(&cpc.mem,a); }
static inline void mwr(uint16_t a,uint8_t v){ mem_wr(&cpc.mem,a,v); }
static int segat(uint16_t a){ uint8_t c=cpc.ga.ram_config; int k=c&7;
    if(!stock) return a>=0xC000?(c>>3)&7:-1;
    if(a>=0x4000&&a<0x8000&&k>=4&&k<=6) return k-4;
    if(a>=0xC000&&(k==1||k==3)) return 3;
    return -1; }
static inline int segk(uint16_t a){ int s=segat(a); return s<0?0:s; }   /* profile key's segment (fixed RAM: 0, as before) */
static uint8_t physr(int blk,int off){ return cpc.ram[blk][off]; }
static uint8_t zrd(uint16_t a){ /* fixed mem: b0, b2 */
    if(a<0x4000) return cpc.ram[0][a];
    if(a>=0x8000&&a<0xC000) return cpc.ram[2][a-0x8000];
    fprintf(stderr,"zrd %x\n",a); return 0;}
static void zwr(uint16_t a,uint8_t v){
    if(a<0x4000) cpc.ram[0][a]=v; else if(a>=0x8000&&a<0xC000) cpc.ram[2][a-0x8000]=v;}
#define KL 0xC3
#define KY17 0xC4
#define KY19 0xCC
#define KY6 0xCB
#define JSTY 0xC2
static char evline[512];
static int nextev(void){ if(!fgets(evline,sizeof evline,evf)) return 0; return evline[0]; }
static uint8_t IKNS[64];
static void fillkl(int *keys,int n){
    for(int i=1;i<=17;i++) cpc.ram[0][JSTY+i]=0;
    /* sort unique */
    int k2[32],m=0;
    for(int i=0;i<n;i++){int k=keys[i]; if(k<16||k>=128)continue; int d=0; for(int j=0;j<m;j++) if(k2[j]==k)d=1; if(!d)k2[m++]=k;}
    for(int i=0;i<m;i++)for(int j=i+1;j<m;j++) if(k2[j]<k2[i]){int t=k2[i];k2[i]=k2[j];k2[j]=t;}
    int x=0;
    for(int i=0;i<m;i++){ int k=k2[i]; cpc.ram[0][KL]=k;
        for(;;){int ik=IKNS[x]; if(k<ik)break; if(k==ik){cpc.ram[0][KY17+x]--; x++; break;} x++;}}
    cpc.ram[0][KY19]&=cpc.ram[0][KY6]^0xff;
    cpc.cpu.c=cpc.ram[0][KL];
}
/* SHOTRAW=1: shots are PGMs of the gate array's hardware colour numbers, the border repainted as &1F (no ink of the
   game's), for tools/shot2png.py (the true CPC palette, cropped to the display); SHOTF may hold a %d (the iteration);
   SHOTEVERY=n takes one every n iterations.  A shot waits for the next vsync, so it is one whole frame. */
static int shotraw=0, shotit=0, shotvs=0;
static void shot(const char *path0) {
    chips_display_info_t di = cpc_display_info(&cpc);
    const uint8_t *fb = di.frame.buffer.ptr; const uint32_t *pal = di.palette.ptr;
    int w = di.screen.width, h = di.screen.height, fw = di.frame.dim.width;
    char path[700]; snprintf(path, sizeof path, path0, shotit);
    FILE *f = fopen(path, "wb");
    if (shotraw) { fprintf(f, "P5\n%d %d\n255\n", w, h); for (int y = 0; y < h; y++) fwrite(fb + (y + di.screen.y) * fw + di.screen.x, 1, w, f); fclose(f); return; }
    fprintf(f, "P6\n%d %d\n255\n", w, h);
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { uint32_t c = pal[fb[(y + di.screen.y) * fw + x + di.screen.x]]; fputc(c & 255, f); fputc((c >> 8) & 255, f); fputc((c >> 16) & 255, f); }
    fclose(f);
}
/* SHOTMS=ms[,ms...]: shots at those emulated times (SHOTF's %d is then the ms); SHOTSTOP=1 stops after the last */
static long shotms[64]; static int nshotms=0, shotmi=0;
static void shotnext(void){ if(shotmi<nshotms){ shotit=(int)shotms[shotmi]; shotpend=(uint64_t)shotms[shotmi++]*4000; } else if(getenv("SHOTSTOP")) stopped=true; }
static int shotnow(void){ int v=cpc.crtc.vs, r=v&&!shotvs; shotvs=v; if(shotraw) cpc.ga.regs.border=0x1F; return r; }
static void die(const char *m){ fprintf(stderr,"STOP iter %d tt100 %d: %s  pc=%04x cfg=%02x\n",iter,tt100,m,cpc.cpu.pc,cpc.ga.ram_config); stopped=true; }
static void sha_like(void){}
extern void sha1_16(const uint8_t*d,size_t n,char*o);
static uint32_t nerr=0;
/* LIVE=file: liveness masks of the BBC reference run (tools/livemask.mjs): per MLOOP iteration, (snaplen+7)/8 bytes,
   bit o set (byte o>>3, bit o&7) = snapshot byte o is dead there (the BBC writes it before it next reads it): the compare
   skips it. POISON=1 (with LIVE): after each MLOOP's compare, every dead byte not in excl.json gets a pseudo-random value
   in CPC memory, so code that reads a dead value diverges later (soundness test of the masks and of the port).
   Iterations past the end of the file are all live. */
static uint8_t *livem; static size_t liven; static int livestride; static int poison; static uint32_t prng=0x12345679;
static long poisoned=0, liveskip=0;
/* DSTORE=prefix: dead-store census over flight iterations. Per writer (seg<<16|pc): .w = bytes written, .d = bytes
   overwritten before any read or dead (gate mask) at the next snapshot; .r = the last reader (key+1) of a live
   write, then its iteration. Low RAM and fixed RAM only (not the screen banks, not the stack page &3C00-&3DFF). */
static uint32_t *dsw,*dsd,*dsrd,*dsri,dslw[65536]; static uint8_t dsfl[65536]; static int proffl;
static inline int isdead(int it,int o){ size_t b=(size_t)it*livestride+(o>>3); return livem&&b<liven&&(livem[b]>>(o&7)&1); }
static inline uint8_t prnd(void){ prng^=prng<<13; prng^=prng>>17; prng^=prng<<5; return prng>>11; }
static void poison_dead(int it){
    if(!poison||!livem) return;
    int o=0;
    for(int r=0;r<nreg;r++) for(int i=0;i<reg_n[r];i++,o++)
        if(isdead(it,o)&&!excl[reg_b[r]+i]){ zwr(reg_z[r]+i,prnd()); poisoned++; }
}
static uint64_t tstate(void){return ticks;}
static int compare_state(void){
    static uint8_t ref[65536];
    if(fread(ref,1,snaplen,snf)!=(size_t)snaplen){ die("trace ended"); return 1;}
    int o=0,bad=0;
    for(int r=0;r<nreg;r++){
        for(int i=0;i<reg_n[r];i++,o++){
            uint16_t ba=reg_b[r]+i;
            uint8_t v=zrd(reg_z[r]+i);
            if(ba==0x36||ba==0x37){ unsigned p16=zrd(0x36)|zrd(0x37)<<8; if(p16>=A_XX21&&p16<A_XX21+0x1800){p16=p16-A_XX21+0x8000; v=ba==0x36?p16&255:p16>>8;} }
            { uint16_t za=reg_z[r]+i; if(dsw&&za<0xC000&&dslw[za]){ if(!excl[ba]&&isdead(iter,o)&&dsfl[za]) dsd[dslw[za]-1]++; dslw[za]=0; } }
            if(excl[ba])continue;
            if(isdead(iter,o)){ liveskip++; continue; }
            if((ba==0xBE||(ba>=0x400&&ba<0x5BC&&(ba-0x400)%37==34))&&v==0x0A&&ref[o]==0x10) continue;
            if(v!=ref[o]){
                if(bad<24) fprintf(stderr,"  diff %s+%d bbc &%04X: z80 %02X ref %02X\n",reg_name[r],i,ba,v,ref[o]);
                bad++;
            }
        }
    }
    return bad;
}
static int playmode=0; static long pkt[64]; static int pkc[64],pkn=0,pki=0;
static void hook(int id){
    z80_t *z=&cpc.cpu;
    if(playmode){ if(id==H_MLOOP){ iter++; if(iter>=maxit) stopped=true; } return; }
    if(verbose>1) fprintf(stderr,"H%d t=%.3f A=%02x sp=%04x\n",id,ticks/4e6,z->a,z->sp);
    switch(id){
    case H_RDK:{ if(getenv("KCALLER")&&iter>=atoi(getenv("KCALLER"))) { fprintf(stderr,"KC it=%d cfg=%02x sp=%04x stk",iter,cpc.ga.ram_config,z->sp); for(int q=0;q<32&&z->sp+q<0x3e00;q+=2) fprintf(stderr," %02x%02x",mrd(z->sp+q+1),mrd(z->sp+q)); fputc(10,stderr); }
#ifdef AGENT
        if(amode){ int ks[64],n=0;
            if(arep){ const char*q=a_next('K'); while(q){ char*e; long v=strtol(q,&e,16); if(e==q||n>=60) break; ks[n++]=(int)v; q=e; } }
            else for(int i=0;i<128;i++) if(akey[i]&&n<60) ks[n++]=i; ardk++; fprintf(aev,"K"); for(int i=0;i<n;i++) fprintf(aev," %x",ks[i]); fputc(10,aev); fillkl(ks,n); break; }
#endif
        int c=nextev(); if(c!='K'){die("event mismatch K"); fprintf(stderr,"got %s",evline); return;}
        int keys[32],n=0; char *p=evline+1; 
        while(1){ char *e; long v=strtol(p,&e,16); if(e==p)break; keys[n++]=v; p=e; }
        fillkl(keys,n);
        break;}
    case H_DKS5:{
#ifdef AGENT
        if(amode){ int k=z->a; int d=akey[k&127];
            if(k==1&&cth!=ctt&&ctap[cth].m&&ctap[cth].code==0x54&&cphase==0) d=1;     /* the monkey's CTRL-H */
            if(arep){ const char*q=a_next('D'); unsigned kk=0,dd=0; if(q) sscanf(q,"%x %u",&kk,&dd);
                if(q&&kk!=(unsigned)k){ fprintf(stderr,"REPLAY: DKS5 key %x want %x at iter %d\n",k,kk,iter); stopped=true; } d=dd; } fprintf(aev,"D %x %d\n",k,d?1:0); z->c=d?(k|0x80):k; break; }
#endif
        int c=nextev(); if(c!='D'){die("event mismatch D"); fprintf(stderr,"got %s",evline); return;}
        unsigned key,d; sscanf(evline+1,"%x %u",&key,&d);
        if(key!=z->a){ die("DKS5 key"); fprintf(stderr,"exp %x got %x\n",key,z->a);}
        z->c=d?(key|0x80):key;
        break;}
    case H_NOISE: for(int i=0;i<3;i++) zwr(A_SOPR+i,0); break;
    case H_LL5: zwr(121,0); break;
    case H_QU5: armPatch=1; break;
    case H_BAY: if(armPatch){ armPatch=0;
#ifdef AGENT
        if(amode) break;
#endif
        int c=nextev(); if(c!='P'){die("event mismatch P");fprintf(stderr,"got %s",evline);return;}
        uint8_t *m=cpc.ram[0];
        m[0xc44]=143; m[0xc3d]=0;m[0xc3e]=1;m[0xc3f]=0x86;m[0xc40]=0xa0; m[0xc60]=0xff;m[0xc61]=0xff;m[0xc67]=4;m[0xc5c]=0xff;m[0xc5f]=1;m[0xc62]=0xff;m[0xc5e]=0x7f;m[0xc41]=70;
        } break;
    case H_MT26:
#ifdef AGENT
        if(amode) break;    /* line input (planet names, commander names): its keys come through RDKEY (TT217) like the rest */
#endif
        die("MT26"); break;
    case H_TT100:{
        if(lastTTiter>=0 && iter-lastTTiter==1){flightTicks+=ticks-lastTT;flightIters++;}
        lastTT=ticks;lastTTiter=iter;tt100++; break;}
    case H_JOY0: case H_JOY1:{
#ifdef AGENT
        if(amode){ int ch=id==H_JOY1; int v=(aval[ch]>>8)&255;
            if(arep){ const char*q=a_next('J'); int c2=0; unsigned vv=0x80; if(q) sscanf(q,"%d %x",&c2,&vv); v=vv; } fprintf(aev,"J %d %x\n",ch,v); cpc.ram[0][0xCA7+ch]=v; }
#endif
        break;}
    case H_MLOOP:{
#ifdef AGENT
        if(amode){ fprintf(aev,"M %d\n",iter); if(arep) a_next('M');
            static uint8_t b[65536]; int o=0; for(int r=0;r<nreg;r++) for(int i=0;i<reg_n[r];i++){ uint8_t v=zrd(reg_z[r]+i); uint16_t ba=reg_b[r]+i;
                if(ba==0x36||ba==0x37){ unsigned p16=zrd(0x36)|zrd(0x37)<<8; if(p16>=A_XX21&&p16<A_XX21+0x1800){p16=p16-A_XX21+0x8000; v=ba==0x36?p16&255:p16>>8;} }
                b[o++]=v; }
            fwrite(b,1,o,asn); poison_dead(iter);
            { static uint8_t t1[0x4000],t3[0x4000]; unsigned char dg[20]; char o0[17],o1[17];
              for(int y=0;y<248;y++)for(int c=0;c<64;c++){ t1[(y>>3)*512+c*8+(y&7)]=cpc.ram[1][(y&7)*0x800+(y>>3)*64+c]; t3[(y>>3)*512+c*8+(y&7)]=cpc.ram[3][(y&7)*0x800+(y>>3)*64+c]; }
              if(getenv("SCRDUMP")&&iter==atoi(getenv("SCRDUMP"))){ char q[700]; snprintf(q,sizeof q,"%s0.bin",getenv("SCRDIR")); FILE*f=fopen(q,"wb"); fwrite(t1,1,0x4000,f); fclose(f); snprintf(q,sizeof q,"%s1.bin",getenv("SCRDIR")); f=fopen(q,"wb"); fwrite(t3,1,0x4000,f); fclose(f); }
            CC_SHA1(t1,0x3000,dg); for(int i=0;i<8;i++) sprintf(o0+2*i,"%02x",dg[i]); CC_SHA1(t3,0x3E00,dg); for(int i=0;i<8;i++) sprintf(o1+2*i,"%02x",dg[i]);
              /* GSTASH bit 7: since a disc command buffer 0 holds no frame (the BBC stashed HAZEL there for DFS, the port
                 doesn't) until f_b0new clears it: its contents are compared again from then on */
              if(A_GSTASH&&(zrd(A_GSTASH)&0x80)) strcpy(o0,"stashed");
              if(getenv("ADUMP")&&iter>=atoi(getenv("ADUMP"))&&iter<=(strchr(getenv("ADUMP"),':')?atoi(strchr(getenv("ADUMP"),':')+1):atoi(getenv("ADUMP")))){   /* ADUMP=it or from:to */ char q[700]; snprintf(q,sizeof q,"%s/cpc.buf.%d",getenv("AOUT"),iter);
                  FILE*f=fopen(q,"wb"); fwrite(t1,1,0x3000,f); fwrite(t3,1,0x3E00,f); fclose(f); }   /* both buffers, BBC layout */
              if(getenv("MEMDUMP")&&iter==atoi(getenv("MEMDUMP"))){ char q[700]; snprintf(q,sizeof q,"%s/cpc.ram.%d",getenv("AOUT"),iter);
                  FILE*f=fopen(q,"wb"); for(int k=0;k<8;k++) fwrite(cpc.ram[k],1,0x4000,f); fclose(f); }   /* all 128K (banks 0-7) */
              fprintf(asc,"%d %s %s\n",iter,o0,o1); }
            if(cmpfrom>=0&&iter==cmpfrom) cmpon=1;
            if(getenv("TRACEIT")&&iter==atoi(getenv("TRACEIT"))) trace=atol(getenv("TRACEN"));
            if(getenv("SHOTEVERY")&&iter%atoi(getenv("SHOTEVERY"))==0&&!shotpend){ shotpend=ticks+1; shotit=iter; }
            iter++; if(iter>=maxit) stopped=true; break; }
#endif
        int c=nextev(); if(c!='M'){die("event mismatch M");fprintf(stderr,"got %s",evline);return;}
        int b=playmode?0:compare_state();
        if(!playmode) poison_dead(iter);
        if(scf){ char ln[128]; int it2; char h0[32],h1[32]; unsigned ac;
          if(fgets(ln,sizeof ln,scf)&&sscanf(ln,"%d %31s %31s %x",&it2,h0,h1,&ac)==4){
            unsigned char dg[20]; char o0[17],o1[17];
            static uint8_t t1[0x4000],t3[0x4000];
            for(int y=0;y<248;y++)for(int c=0;c<64;c++){ t1[(y>>3)*512+c*8+(y&7)]=cpc.ram[1][(y&7)*0x800+(y>>3)*64+c]; t3[(y>>3)*512+c*8+(y&7)]=cpc.ram[3][(y&7)*0x800+(y>>3)*64+c]; }
            CC_SHA1(t1,0x3000,dg); for(int i=0;i<8;i++) sprintf(o0+2*i,"%02x",dg[i]);
            CC_SHA1(t3,0x3E00,dg); for(int i=0;i<8;i++) sprintf(o1+2*i,"%02x",dg[i]);
            if(getenv("MEMDUMP")&&iter==atoi(getenv("MEMDUMP"))){ char q[700]; snprintf(q,sizeof q,"%sram.bin",getenv("SCRDIR")); FILE*f=fopen(q,"wb"); for(int k=0;k<8;k++) fwrite(cpc.ram[k],1,0x4000,f); fclose(f); }
            int d0=strcmp(o0,h0),d1=strcmp(o1,h1);
            if((d0||d1)&&getenv("SCRALL")) fprintf(stderr,"SCRDIFF %d %d %d\n",iter,d0!=0,d1!=0);
            if((d0||d1)&&!scrbad){ scrbad=1; fprintf(stderr,"SCREEN differs first at iter %d: buf0 %s buf1 %s\n",iter,d0?"DIFF":"ok",d1?"DIFF":"ok"); 
              FILE*f=fopen("/tmp/scr1.bin","wb"); fwrite(t1,1,0x4000,f); fclose(f); f=fopen("/tmp/scr3.bin","wb"); fwrite(t3,1,0x4000,f); fclose(f);
              if(getenv("SCRSTOP")) stopped=true; }
          } }
        if(cmpfrom>=0&&iter==cmpfrom){cmpon=1;}
        if(getenv("SHOT")&&iter==atoi(getenv("SHOT"))){ shotpend=ticks+4000000/25*3; shotit=iter; }
        if(getenv("SHOTEVERY")&&iter%atoi(getenv("SHOTEVERY"))==0&&!shotpend){ shotpend=ticks+1; shotit=iter; }
        if(getenv("TRACEIT")&&iter==atoi(getenv("TRACEIT"))) trace=atol(getenv("TRACEN"));
        if(b){ fprintf(stderr,"DIVERGED at iter %d: %d bytes\n",iter,b); stopped=true; return;}
        iter++;
        if(verbose&&iter%100==0) fprintf(stderr,"it %d t=%.2fs\n",iter,ticks/4e6);
        if(iter>=maxit) stopped=true;
        break;}
    }
}
static uint16_t *lmap_fix, *lmap_seg[8]; static uint8_t *lliv_fix,*lliv_seg[8];
static uint8_t *trc; static size_t trcn, trcp; static int in_irq=0; static uint16_t A_ZIRQ,A_ZIRQ9; static long cmpcount=0; static int skipw=0;
static int watch=-1; static uint8_t *wrc; static size_t wrn,wrp; static uint8_t wrel[256][256];
static uint64_t lastpins; static struct{uint16_t pc,bc,de,hl,sp;uint8_t cfg,a,f;} ring[256]; static unsigned ringp=0;
static uint32_t *prof=0;
static uint8_t (*smap)[16384]; static uint8_t *xcfg; static uint8_t *scrpc; /* SCRPC=file (bank_ scratch): per (seg<<16|pc) of the instruction: 1 wr &4000-7FFF, 2 rd there (not row31/hole), 4 rd row31/hole, 8 rd/wr &C000+, 16 rd/wr &8000-BFFF */
static uint32_t *profs; static uint16_t curkey; static int curseg;
/* fixed code (link_tail.py fcode.txt: 'lo hi' hex, one unit a line): code the link put in fixed RAM holes, not WILD there */
static unsigned fc_lo[512],fc_hi[512]; static int nfc=0;
static unsigned stkfloor=0x3000; static unsigned lf_lo[64],lf_hi[64]; static int nlf=0;
static int lowfix(unsigned a){ for(int i=0;i<nlf;i++) if(a>=lf_lo[i]&&a<lf_hi[i]) return 1; return 0; }
static int fcok(unsigned pc){ for(int i=0;i<nfc;i++) if(pc>=fc_lo[i]&&pc<fc_hi[i]) return 1; return 0; }
static uint32_t *wprof;   /* WPROF=file: memory writes per (segment, address), as RPROF */
static uint32_t *rprof;   /* RPROF=file: memory reads (not M1) per (segment, address), segment 0 below &C000 */
static uint32_t *profc;   /* PROFCNT=file: M1 opcode fetches per (segment, pc) (a prefixed instruction counts at each prefix byte) */
/* BOOT=1 (with DISK=a game disc, tools/mkdsk.py --game): no image is put in; the machine starts from its ROMs, BOOTKEYS
   (default run"elite and RETURN) is typed from 3s, and when the loader enters the game (an opcode fetch at ENTRY in C0)
   all 128K is compared with the image the harness would have put in (BOOT: n bytes differ ...); the run then goes on
   as usual (BOOTSTOP=1 stops it there).  BOOTDUMP=file writes the RAM at that point. */
static int booting=0; static unsigned bootent; static uint8_t *bootimg; static const char *bootkeys;
static void bootstep(uint64_t pins){
    if(shotnow()&&shotpend&&ticks>shotpend){ shotpend=0; shot(getenv("SHOTF")?getenv("SHOTF"):"/tmp/shot.ppm"); shotnext(); }
    if(ticks>=12000000ull&&(ticks-12000000ull)%200000ull==0){ uint64_t i=(ticks-12000000ull)/200000ull;   /* a key every 100ms from 3s, held 50ms */
        if(i/2<strlen(bootkeys)){ if(i&1) cpc_key_up(&cpc,bootkeys[i/2]); else cpc_key_down(&cpc,bootkeys[i/2]); } }
    uint64_t want=Z80_M1|Z80_MREQ|Z80_RD;
    if((pins&want)==want&&Z80_GET_ADDR(pins)==bootent&&cpc.ga.ram_config==0){
        booting=0; long nd=0; int nr=0;
        for(int k=0;k<8;k++) for(int a=0;a<0x4000;a++) if(cpc.ram[k][a]!=bootimg[k*0x4000+a]){ nd++;
            if(nr<16&&(a==0||cpc.ram[k][a-1]==bootimg[k*0x4000+a-1])){ int e=a; while(e<0x4000&&cpc.ram[k][e]!=bootimg[k*0x4000+e]) e++; fprintf(stderr,"BOOT: bank %d &%04x-&%04x differs\n",k,a,e-1); nr++; } }
        fprintf(stderr,"BOOT: entry &%04x reached at %.2fs, %ld bytes of 128K differ from the image\n",bootent,ticks/4e6,nd);
        if(getenv("BOOTDUMP")){ FILE*f=fopen(getenv("BOOTDUMP"),"wb"); for(int k=0;k<8;k++) fwrite(cpc.ram[k],1,0x4000,f); fclose(f); }
        if(getenv("BOOTSTOP")&&atoi(getenv("BOOTSTOP"))) stopped=true; }
}
static void dbg(void *ud,uint64_t pins){
    (void)ud; ticks++;
    if(booting){ bootstep(pins); return; }
    if(playmode&&pki<pkn&&(long)(ticks/4000)>=pkt[pki]){ int c=pkc[pki]; if(c>=0) cpc_key_down(&cpc,c); else cpc_key_up(&cpc,-c); pki++; }
#ifdef AGENT
    if(amode&&!arep&&ticks>=anext){ anext+=80000;
        if(ajit){ ajit^=ajit<<13; ajit^=ajit>>17; ajit^=ajit<<5; anext+=(int)(ajit%16001)-8000; }
        memcpy(aview,cpc.ram[0],0x1F1E);
        for(int r=0;r<nreg;r++){ if(!strcmp(reg_name[r],"UP")) for(int i=0;i<reg_n[r];i++) aview[0x2E00+i]=zrd(reg_z[r]+i);
            if(!strcmp(reg_name[r],"NA%")) for(int i=0;i<reg_n[r];i++) aview[0x359A+i]=zrd(reg_z[r]+i); }
        if(aparked){ int m=0; for(uint8_t i=cqh;i!=cqt;i=(i+1)&CQM) m|=cq[i].m; for(uint8_t i=cth;i!=ctt;i=(i+1)&CQM) m|=ctap[i].m; aparked=m; }
        aio.ram=aview; if(!aparked){ player_frame(); a_monkey(); }
        { int polled=ardk!=ardk_seen; ardk_seen=ardk; anopoll=polled?0:anopoll+1;
          aio.taps_done+=cq_step(aqf,!agate||polled||anopoll>=100); }
        aqf++; if(!aparked) aio.frame++; }
#endif
    if(shotnow()&&shotpend&&ticks>shotpend){ shotpend=0; shot(getenv("SHOTF")?getenv("SHOTF"):"/tmp/shot.ppm"); shotnext(); }
    if(profs && (!proffl || (lastTTiter>=0 && iter-lastTTiter<=1 && tt100>2))) profs[(uint32_t)curkey + (((uint32_t)curseg)<<16)]++;
    if(wlog>=0){ uint64_t wm=Z80_MREQ|Z80_WR; if((pins&wm)==wm && (lastpins&wm)!=wm && Z80_GET_ADDR(pins)==wlog){ fprintf(stderr,"WL [%04x]=%02x pc=%04x cfg=%02x hl=%02x%02x de=%02x%02x bc=%02x%02x a=%02x iter=%d sp=%04x pc=%04x ret=%02x%02x\n",wlog,Z80_GET_DATA(pins),ring[(ringp-1)&255].pc,cpc.ga.ram_config,cpc.cpu.h,cpc.cpu.l,cpc.cpu.d,cpc.cpu.e,cpc.cpu.b,cpc.cpu.c,cpc.cpu.a,iter,cpc.cpu.sp,cpc.cpu.pc,mrd(cpc.cpu.sp+1),mrd(cpc.cpu.sp));} }
    /* screen row 31 (offset &7C0-&7FF of the 2K blocks 0-7 at &4000) holds the far-call thunks (link_tail.py): a
       write there is a bug (never drawn, never compared otherwise) */
    { uint64_t wm=Z80_MREQ|Z80_WR;
      if((pins&wm)==wm && (lastpins&wm)!=wm){ uint16_t a=Z80_GET_ADDR(pins);
        if(a>=0x4000&&a<0x8000&&(a&0x7C0)==0x7C0&&!stopped){ fprintf(stderr,"ROW31WRITE [%04x]=%02x pc=%04x cfg=%02x iter=%d\n",a,Z80_GET_DATA(pins),cpc.cpu.pc,cpc.ga.ram_config,iter); stopped=true; }
        /* BANKW=file (STOCK): per (segment<<16|pc) of the writer, writes to &4000-&7FFF while banks 4-6 are there (their
           own data and code stores; a screen write that should go to bank 3 at &C000 lands here too: step 5) */
        if(bankw&&a>=0x4000&&a<0x8000&&(cpc.ga.ram_config&7)>=4&&(cpc.ga.ram_config&7)<=6) bankw[(uint32_t)curkey+(((uint32_t)curseg)<<16)]++;
        /* bank 1's dashboard rows 24-30 (offset &600-&7BF of each 2K block) hold read-only data (link.py SCRH1) */
        if(a>=0x4000&&a<0x8000&&(a&0x7FF)>=0x600&&(cpc.ga.ram_config&7)<=1&&!stopped){ fprintf(stderr,"HOLEWRITE [%04x]=%02x pc=%04x cfg=%02x iter=%d\n",a,Z80_GET_DATA(pins),cpc.cpu.pc,cpc.ga.ram_config,iter); stopped=true; } } }
    if(lmap_fix&&wcode){ uint64_t wm=Z80_MREQ|Z80_WR;
      if((pins&wm)==wm && (lastpins&wm)!=wm){ uint16_t a=Z80_GET_ADDR(pins);
        if(segat(a)>=0 && segat(cpc.cpu.pc)>=0 && lmap_seg[segat(a)][a]){ fprintf(stderr,"CODEWRITE [%04x]=%02x cfg %02x pc %04x (6502 %04x)\n",a,Z80_GET_DATA(pins),cpc.ga.ram_config,cpc.cpu.pc,lmap_seg[segat(a)][a]);
          for(int i=0;i<30;i++){int j=(ringp-30+i)&255; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%04x de%04x hl%04x sp%04x\n",ring[j].pc,ring[j].cfg,ring[j].a,ring[j].f,ring[j].bc,ring[j].de,ring[j].hl,ring[j].sp);} stopped=true; } } }
    if(cmpon&&!in_irq&&wrc){
        uint64_t wm=Z80_MREQ|Z80_WR;
        if((pins&wm)==wm && (lastpins&wm)!=wm){
            uint16_t a=Z80_GET_ADDR(pins); uint8_t v=Z80_GET_DATA(pins);
            if(a>=0x4000&&a<0x8000){ int o=a-0x4000; int y=o>>11; int rr=o&0x7FF; a=0x4000+(rr>>6)*512+(rr&63)*8+y; }
            if(a==wlog) fprintf(stderr,"WL [%04x]=%02x n=%ld wn=%ld pc=%04x\n",a,v,cmpcount,(long)wrp/3,cpc.cpu.pc);
            int ok= a>=0x4000 ? (a<0x8000 && !(a>=0x7000&&!(cpc.ga.ram_config&2))) : a<0x1F1E;
            if(ok&&!((a>=0x100&&a<0x400)||(a>=0xd00&&a<0xe00)||(a>=0xc2&&a<=0xd4)||a==0xfc||lowfix(a))){
                size_t q=wrp; int found=0;
                for(int w=0;w<64&&q+3<=wrn;w++,q+=3){ if((wrc[q]|wrc[q+1]<<8)==a&&wrc[q+2]==v){found=1;break;} }
                if(!found){
                    int rel=0; /* value differs but same address: pointer relocation tolerated in low RAM */
                    if((wrc[wrp]|wrc[wrp+1]<<8)==a && a<0x4000 && v!=wrc[wrp+2]) rel=1;
                    if(rel){ if(wrel[wrc[wrp+2]][v]){wrp+=3;goto wdone;} }
                    fprintf(stderr,"WRITE MISMATCH z80 [%04x]=%02x  bbc next [%02x%02x]=%02x [%02x%02x]=%02x n=%ld wn=%ld\n",a,v,wrc[wrp+1],wrc[wrp],wrc[wrp+2],wrc[wrp+4],wrc[wrp+3],wrc[wrp+5],cmpcount,(long)wrp/3);
                    for(int i=0;i<40;i++){int j=(ringp-40+i)&255; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%04x de%04x hl%04x sp%04x\n",ring[j].pc,ring[j].cfg,ring[j].a,ring[j].f,ring[j].bc,ring[j].de,ring[j].hl,ring[j].sp);}
                    if(a<0x4000 && getenv("WTOL")){ wrel[wrc[wrp+2]][v]=1; wrp+=3; fprintf(stderr,"(tolerated)\n"); }
                    else stopped=true;
                } else wrp=q+3;
                wdone: ;
            }
        }
    }
    /* SMAP=file: per screen-bank byte (banks 1, 3 at &4000) bit 0 written, bit 1 read, bit 2 fetched (M1);
       XCFG=file: per (seg<<16|pc) bit 0 fetched with bank 1 at &4000, bit 1 with bank 3 (screen audit) */
    if(smap){ uint16_t a=Z80_GET_ADDR(pins); int k=cpc.ga.ram_config&7;
      if(a>=0x4000&&a<0x8000&&(k<=1||k==3)){ int bi=k==3; uint64_t wm=Z80_MREQ|Z80_WR, rm=Z80_MREQ|Z80_RD;
        if((pins&wm)==wm&&(lastpins&wm)!=wm) smap[bi][a-0x4000]|=1;
        else if((pins&rm)==rm&&(lastpins&rm)!=rm) smap[bi][a-0x4000]|=(pins&Z80_M1)?4:2; } }
    if(xcfg){ uint64_t want=Z80_M1|Z80_MREQ|Z80_RD; if((pins&want)==want&&(lastpins&want)!=want){ uint16_t pc=Z80_GET_ADDR(pins); int k=cpc.ga.ram_config&7;
        xcfg[(uint32_t)pc+((uint32_t)segk(pc)<<16)]|=k==3?2:1; } }
    if(scrpc){ uint64_t wm=Z80_MREQ|Z80_WR, rm=Z80_MREQ|Z80_RD; int w=(pins&wm)==wm&&(lastpins&wm)!=wm, r=(pins&rm)==rm&&(lastpins&rm)!=rm&&!(pins&Z80_M1);
      if(w||r){ uint16_t a=Z80_GET_ADDR(pins); uint32_t key=(uint32_t)curkey+(((uint32_t)curseg)<<16); int k=cpc.ga.ram_config&7;
        if(a>=0x4000&&a<0x8000&&(k<=1||k==3)){ int spec=((a&0x7C0)==0x7C0)||((a&0x7FF)>=0x600&&k<=1); scrpc[key]|= w?(k==3?32:1):(spec?4:(k==3?64:2)); }
        else if(a>=0xC000) scrpc[key]|=8; else if(a>=0x8000) scrpc[key]|=16; } }
    if(rprof){ uint64_t rm=Z80_MREQ|Z80_RD; if((pins&rm)==rm && (lastpins&rm)!=rm && !(pins&Z80_M1)){ uint16_t a=Z80_GET_ADDR(pins);
        rprof[(uint32_t)a+((uint32_t)segk(a)<<16)]++; } }
    if(wprof){ uint64_t wm=Z80_MREQ|Z80_WR; if((pins&wm)==wm && (lastpins&wm)!=wm){ uint16_t a=Z80_GET_ADDR(pins);
        wprof[(uint32_t)a+((uint32_t)segk(a)<<16)]++; } }
    if(dsw){ uint64_t wm=Z80_MREQ|Z80_WR, rm=Z80_MREQ|Z80_RD; uint16_t a=Z80_GET_ADDR(pins);
      if(!(a>=0x4000&&a<0x8000)&&a<0xC000&&!(a>=0x3C00&&a<0x3E00)){
        if((pins&wm)==wm && (lastpins&wm)!=wm){ uint32_t key=(uint32_t)curkey+(((uint32_t)curseg)<<16); int fl=lastTTiter>=0&&iter-lastTTiter<=1&&tt100>2;
            if(dslw[a]&&dsfl[a]) dsd[dslw[a]-1]++;
            dslw[a]=key+1; dsfl[a]=fl; if(fl) dsw[key]++; }
        else if((pins&rm)==rm && (lastpins&rm)!=rm && !(pins&Z80_M1)){ if(dslw[a]&&dsfl[a]){ dsrd[dslw[a]-1]=(uint32_t)curkey+(((uint32_t)curseg)<<16)+1; dsri[dslw[a]-1]=iter; } dslw[a]=0; } } }
    uint64_t want=Z80_M1|Z80_MREQ|Z80_RD;
    if((pins&want)==want && (lastpins&want)!=want){
        uint16_t pc=Z80_GET_ADDR(pins);
        curkey=pc; curseg=segk(pc);
        if(profc && (!proffl || (lastTTiter>=0 && iter-lastTTiter<=1 && tt100>2))) profc[(uint32_t)curkey + (((uint32_t)curseg)<<16)]++;
        /* zxl with a pointer into &C000-&FFFF: it reads/writes the KZSCR scratch page, not the paged segment (a
           pointer to segment data here is a link bug: tools/link.py ZXL check) */
        if(pc==A_ZXL&&A_ZXL&&cpc.cpu.h>=0xC0){ if(nzxlhi++<5) fprintf(stderr,"ZXLHI ptr=%02x%02x seg=%d ret=%02x%02x iter=%d\n",cpc.cpu.h,cpc.cpu.l,segat(pc),mrd(cpc.cpu.sp+1),mrd(cpc.cpu.sp),iter); }
        { static int pcd=-2; if(pcd==-2) pcd=getenv("PCDUMP")?strtol(getenv("PCDUMP"),0,16):-1; if((pc==pcd||(getenv("PCDUMP2")&&pc==strtol(getenv("PCDUMP2"),0,16)))&&iter>=atoi(getenv("PCDIT")?getenv("PCDIT"):"0")&&(!getenv("PCDCFG")||cpc.ga.ram_config==strtol(getenv("PCDCFG"),0,16))){ fprintf(stderr,"PD it=%d cfg=%02x pc=%04x xsav=%02x inwk:",iter,cpc.ga.ram_config,pc,mrd(0x7D)); for(int k=0;k<9;k++) fprintf(stderr," %02x",mrd(0x9C+k)); fprintf(stderr," 31:%02x",mrd(0xBB));
              if(getenv("PCDMEM")){ const char*q=getenv("PCDMEM"); while(*q){ char*e; unsigned a=strtoul(q,&e,16),l=1; if(*e==':') l=strtoul(e+1,&e,10); fprintf(stderr," [%04x]",a); for(unsigned k=0;k<l;k++) fprintf(stderr," %02x",mrd(a+k)); q=*e==','?e+1:e; if(e==q&&*q!=',') break; } }   /* PCDMEM=addr:len,... */
              fprintf(stderr," ret=%02x%02x a%02x f%02x bc%02x%02x de%02x%02x hl%02x%02x ix%04x iy%04x\n",mrd(cpc.cpu.sp+1),mrd(cpc.cpu.sp),cpc.cpu.a,cpc.cpu.f,cpc.cpu.b,cpc.cpu.c,cpc.cpu.d,cpc.cpu.e,cpc.cpu.h,cpc.cpu.l,cpc.cpu.ix,cpc.cpu.iy); } }
        if(trace>0){trace--; z80_t*z=&cpc.cpu; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%02x%02x de%02x%02x hl%02x%02x sp%04x\n",pc,cpc.ga.ram_config,z->a,z->f,z->b,z->c,z->d,z->e,z->h,z->l,z->sp);}
        { static int nops=0; if(mrd(pc)==0&&segat(pc)>=0) nops++; else nops=0;
          if(nops==4&&!stopped){ fprintf(stderr,"NOPS at %04x\n",pc); for(int i=0;i<200;i++){int j=(ringp-200+i)&255; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%04x de%04x hl%04x sp%04x\n",ring[j].pc,ring[j].cfg,ring[j].a,ring[j].f,ring[j].bc,ring[j].de,ring[j].hl,ring[j].sp);} stopped=true; return; } }
        /* CFGBYTE: the configuration byte at &7FFF of the bank at &4000 (rt.asm) must name the configuration in force
           (512K: its low bits, &C1/&C3; STOCK: all of it); CFGCHK=0 turns the check off (builds before it) */
        { static int cc=-1; if(cc<0) cc=!getenv("CFGCHK")||atoi(getenv("CFGCHK")); uint8_t c=cpc.ga.ram_config; int k=c&7;
          if(cc&&c&&!stopped&&(k==1||k==3||(stock&&k>=4&&k<=6))&&mrd(0x7FFF)!=(0xC0|(stock?c:k))){ fprintf(stderr,"CFGBYTE &7FFF=%02x cfg=%02x pc=%04x iter=%d\n",mrd(0x7FFF),c,pc,iter); stopped=true; return; } }
        if(stock&&!stopped){ uint8_t c=cpc.ga.ram_config; int k=c&7; const char*why=0;
            if(c) stockboot=0;
            if(c&0x38) why="config with page bits (512K expansion)";
            else if(k==2||k==7||(k==0&&!stockboot)) why="config not C1/C3/C4/C5/C6";
            else if(pc>=0x4000&&pc<0x8000&&k<=3&&(pc&0x7C0)!=0x7C0) why="fetch from a screen bank at &4000 outside row 31";
            else if(pc>=0xC000&&k>=4) why="fetch from bank 3 at &C000";
            if(why){ fprintf(stderr,"STOCK %s: pc=%04x cfg=%02x iter=%d\n",why,pc,c,iter); for(int i=0;i<40;i++){int j=(ringp-40+i)&255; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%04x de%04x hl%04x sp%04x\n",ring[j].pc,ring[j].cfg,ring[j].a,ring[j].f,ring[j].bc,ring[j].de,ring[j].hl,ring[j].sp);} stopped=true; return; } }
        /* SP outside the stack is legal with interrupts off (MAL1's POP-based slot copy) */
        { z80_t*z=&cpc.cpu; int k=ringp++&255; ring[k].pc=pc; ring[k].cfg=cpc.ga.ram_config; ring[k].a=z->a;ring[k].f=z->f;ring[k].bc=z->b<<8|z->c;ring[k].de=z->d<<8|z->e;ring[k].hl=z->h<<8|z->l;ring[k].sp=z->sp;
          if((((pc<0x1F1E||(pc>=0x2C00&&pc<0xC000&&!(pc>=0x4000&&pc<0x7800&&(pc&0x7C0)==0x7C0)&&segat(pc)<0))&&!fcok(pc))||((z->sp<stkfloor||z->sp>0x3E00)&&!spok(z->sp,z->iff1))||(invchk&&segat(pc)>=0&&(z->b||z->d)))&&!stopped&&ringp>500&&pc!=0x3F3F){ fprintf(stderr,"WILD pc=%04x\n",pc); for(int i=0;i<160;i++){int j=(ringp-160+i)&255; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%04x de%04x hl%04x sp%04x\n",ring[j].pc,ring[j].cfg,ring[j].a,ring[j].f,ring[j].bc,ring[j].de,ring[j].hl,ring[j].sp);} stopped=true; return; } }
        if(cmpon){
            if(pc==A_ZIRQ) in_irq=1;
            if(!in_irq){
              int seg=segat(pc);
              uint16_t ba=seg>=0?lmap_seg[seg][pc]:lmap_fix[pc];
              if(ba){
                uint8_t lv=seg>=0?lliv_seg[seg][pc]:lliv_fix[pc];
                z80_t*z=&cpc.cpu; size_t q=trcp; int found=0;
                static int pend=0;
                if((trc[q]|trc[q+1]<<8)==ba){ found=1; pend=0; }
                else if(pend==0){ pend=1; goto cmpskip2; }
                else { pend=0;
                  for(int w=0;w<500&&q+6<=trcn;q+=6){ int bp=trc[q]|trc[q+1]<<8; if(bp==ba){found=1;break;} if(!((bp>=0x85DD&&bp<=0x85E1)||(bp>=0x2969&&bp<=0x296F)))w++; }
                }
                static int miss=0;
                if(!found){ if(++miss>64&&!getenv("NOLOST")){fprintf(stderr,"CMP: z80 at 6502 %04x lost; bbc next %02x%02x (n=%ld)\n",ba,trc[trcp+1],trc[trcp],cmpcount); cmpon=0; stopped=true;} }
                else {
                  if(q!=trcp){ static int ns=0; if(q-trcp>6 && ns++<60) fprintf(stderr,"SKIP %ld at %04x n=%ld (bbc expected %02x%02x)\n",(long)(q-trcp)/6,ba,cmpcount,trc[trcp+1],trc[trcp]); }
                  uint8_t a=trc[q+2],x=trc[q+3],y=trc[q+4];
                  static int st=0; st|=(lv>>4);
                  if(ba==watch) fprintf(stderr,"W %04x n=%ld bbc A%02x X%02x Y%02x z80 A%02x X%02x Y%02x st%x lv%x sp%04x\n",ba,cmpcount,a,x,y,z->a,z->c,z->e,st,lv,z->sp);
                  if(a==z->a)st&=~1; if(x==z->c)st&=~2; if(y==z->e)st&=~4;
                  { static uint8_t pair[256][256]; static int pinit=0;
                    if(!pinit){pinit=1; for(int k=0;k<0x1B;k++) pair[0xC0+k][0x80+k]=1;}
                    if((st&1)&&a!=z->a)pair[a][z->a]=1; if((st&2)&&x!=z->c)pair[x][z->c]=1; if((st&4)&&y!=z->e)pair[y][z->e]=1;
                    if(a!=z->a&&pair[a][z->a]){st|=1; if(verbose>3)fprintf(stderr,"PAIR A at %04x %02x/%02x\n",ba,a,z->a);} if(x!=z->c&&pair[x][z->c])st|=2; if(y!=z->e&&pair[y][z->e])st|=4; }
                  lv&=~st;
                  if(q!=trcp && (((lv&1)&&a!=z->a)||((lv&2)&&x!=z->c)||((lv&4)&&y!=z->e))){ goto cmpskip; }
                  if(((lv&1)&&a!=z->a)||((lv&2)&&x!=z->c)||((lv&4)&&y!=z->e)){
                    fprintf(stderr,"CMP MISMATCH at 6502 %04x (n=%ld q=%ld, live %x): bbc A%02x X%02x Y%02x p%02x  z80 A%02x X%02x Y%02x f%02x\n",ba,cmpcount,(long)q/6,lv,a,x,y,trc[q+5],z->a,z->c,z->e,z->f);
                    for(int i=0;i<40;i++){size_t r=q-6*(39-i); if(r<trcn) fprintf(stderr,"  B %02x%02x a%02x x%02x y%02x p%02x\n",trc[r+1],trc[r],trc[r+2],trc[r+3],trc[r+4],trc[r+5]);}
                    for(int i=0;i<250;i++){int j=(ringp-250+i)&255; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%04x de%04x hl%04x sp%04x\n",ring[j].pc,ring[j].cfg,ring[j].a,ring[j].f,ring[j].bc,ring[j].de,ring[j].hl,ring[j].sp);}
                    cmpon=0; stopped=true; 
                  }
                  miss=0; trcp=q+6; cmpcount++;
                  if(trcp+6>trcn){fprintf(stderr,"CMP: trace end OK after %ld\n",cmpcount);cmpon=0;}
                  cmpskip: ;
                  cmpskip2: ;
                }
              }
            }
            if(pc==A_ZIRQ9+1) in_irq=0;
        }
#ifdef AGENT
        if(discfix&&pc==A_ZMOTOFF&&mrd(pc)==0x01&&mrd(pc+1)==0x7E&&mrd(pc+2)==0xFA&&mrd(pc+3)==0xAF){
            crtc_w(4,38); crtc_w(6,24); crtc_w(7,34); mwr(A_ZIRQJ,A_KZIRQC&255); ndisc++; }
#endif
        int id;
        { int sg=segat(pc); id=sg>=0?hookseg[sg][pc]:hookfix[pc]; }
        if(id) hook(id);
    }
    lastpins=pins;
}
static void *slurp(const char *p,size_t *n){FILE *f=fopen(p,"rb"); if(!f){fprintf(stderr,"no %s\n",p);exit(1);} fseek(f,0,SEEK_END);long l=ftell(f);fseek(f,0,SEEK_SET);void *b=malloc(l+1);fread(b,1,l,f);fclose(f);*n=l;return b;}
static void loadto(int blk,int off,const char *path){size_t n;uint8_t*d=slurp(path,&n); if(off+n>0x4000){fprintf(stderr,"overflow %s\n",path);exit(1);} memcpy(&cpc.ram[blk][off],d,n);free(d);}
int main(int argc,char**argv){
    { static char ob[600]; snprintf(ob,sizeof ob,"%sbuild/out/",getenv("ELITE_ROOT")?getenv("ELITE_ROOT"):"/Users/ebenupton/elite_cpc/"); OUT=argc>1?argv[1]:ob; }
    { static char rb[600]; snprintf(rb,sizeof rb,"%sref/gate/",getenv("ELITE_SHARED")?getenv("ELITE_SHARED"):"/Users/ebenupton/elite_cpc_up/"); REF=argc>2?argv[2]:rb; }
    if(argc>3) maxit=atoi(argv[3]);
    stock=getenv("STOCK")?atoi(getenv("STOCK")):0;     /* (and a stock build: build/out/stock.txt, below) */
    A_ZXL=symval(OUT,"zxl");
    if(!getenv("STOCK")){ char q[700]; snprintf(q,sizeof q,"%sstock.txt",OUT); FILE*f=fopen(q,"r"); if(f){ stock=1; fclose(f); } }   /* a stock build runs STOCK=1 */
    { char q[700]; snprintf(q,sizeof q,"%sstack.txt",OUT); FILE*f=fopen(q,"r"); if(f){ if(fscanf(f,"%x",&stkfloor)!=1) stkfloor=0x3000; fclose(f); } }
    { char q[700]; snprintf(q,sizeof q,"%slowfix.txt",OUT); FILE*f=fopen(q,"r"); if(f){ while(nlf<64&&fscanf(f,"%x %x",&lf_lo[nlf],&lf_hi[nlf])==2) nlf++; fclose(f); } }
    { char q[700]; snprintf(q,sizeof q,"%sfcode.txt",OUT); FILE*f=fopen(q,"r"); if(f){ while(nfc<512&&fscanf(f,"%x %x",&fc_lo[nfc],&fc_hi[nfc])==2) nfc++; fclose(f); } }
    { char q[700]; snprintf(q,sizeof q,"%sspok.txt",OUT); FILE*f=fopen(q,"r"); if(f){ while(nspok<16&&fscanf(f,"%x %x",&spok_lo[nspok],&spok_hi[nspok])==2) nspok++; fclose(f); } }
    if(getenv("V")) verbose=atoi(getenv("V")); if(getenv("TRACE")) trace=atol(getenv("TRACE"));
    const char *roms=getenv("CPC_ROMS")?getenv("CPC_ROMS"):"/Users/ebenupton/CLK/ROMImages/AmstradCPC";   /* os6128.rom, basic6128.rom, amsdos.rom */ char p[1024]; size_t n;
    snprintf(p,sizeof p,"%s/os6128.rom",roms); void*os=slurp(p,&n);
    snprintf(p,sizeof p,"%s/basic6128.rom",roms); void*bs=slurp(p,&n);
    snprintf(p,sizeof p,"%s/amsdos.rom",roms); void*am=slurp(p,&n);
    cpc_init(&cpc,&(cpc_desc_t){.type=CPC_TYPE_6128,.roms.cpc6128={.os={os,0x4000},.basic={bs,0x4000},.amsdos={am,0x4000}}});
    /* the keypad's f0-f9 as key codes &E0-&E9 (PLAY=ms:#e0:hold): chips' own &F1-&FA have f0 and f4-f9 at the wrong
       matrix places (line and bit swapped) */
    { static const uint8_t fk[10][2]={{1,7},{1,5},{1,6},{0,5},{2,4},{1,4},{0,4},{1,2},{1,3},{0,3}};
      for(int i=0;i<10;i++) kbd_register_key(&cpc.kbd,0xE0+i,fk[i][0],fk[i][1],0); }
    cpc.debug.stopped=&stopped; cpc.debug.callback.func=dbg;
    /* let firmware init a little then take over */
    /* images */
    memset(cpc.ram,0,sizeof cpc.ram);
    snprintf(p,sizeof p,"%sinit.main",REF); uint8_t*mn=slurp(p,&n);
    memcpy(cpc.ram[0],mn,0x1F1E);
    memcpy(cpc.ram[1],mn+0x4000,0x4000);
    snprintf(p,sizeof p,"%sinit.shadow",REF); uint8_t*sh=slurp(p,&n);
    memcpy(cpc.ram[3],sh+0x1000,0x4000);
    { uint8_t t[0x4000]; for(int b=1;b<=3;b+=2){ memcpy(t,cpc.ram[b],0x4000); memset(cpc.ram[b],0,0x4000);
        for(int y=0;y<248;y++)for(int c=0;c<64;c++) cpc.ram[b][(y&7)*0x800+(y>>3)*64+c]=t[(y>>3)*512+c*8+(y&7)]; } }
    FILE *lm; snprintf(p,sizeof p,"%sloadmap.txt",OUT); lm=fopen(p,"r");
    char fn[256]; int blk,off;
    while(fscanf(lm,"%255s %d %d",fn,&blk,&off)==3){snprintf(p,sizeof p,"%s%s",OUT,fn); if(stock&&blk>7){ fprintf(stderr,"STOCK: %s loads into RAM block %d (512K expansion)\n",fn,blk); exit(1); } loadto(blk,off,p);}
    fclose(lm);
    /* hooks file: id addr page */
    snprintf(p,sizeof p,"%shooks.txt",OUT); FILE*hf=fopen(p,"r"); char nm[64]; unsigned ad; int pg;
    int ent=0; 
    while(fscanf(hf,"%63s %x %d",nm,&ad,&pg)==3){
        int id=0;
        if(!strcmp(nm,"RDK"))id=H_RDK; else if(!strcmp(nm,"DKS5"))id=H_DKS5; else if(!strcmp(nm,"NOISE"))id=H_NOISE;
        else if(!strcmp(nm,"LL5"))id=H_LL5; else if(!strcmp(nm,"JOY0"))id=H_JOY0; else if(!strcmp(nm,"JOY1"))id=H_JOY1; else if(!strcmp(nm,"MLOOP"))id=H_MLOOP; else if(!strcmp(nm,"TT100"))id=H_TT100;
        else if(!strcmp(nm,"QU5"))id=H_QU5; else if(!strcmp(nm,"BAY"))id=H_BAY; else if(!strcmp(nm,"MT26"))id=H_MT26;
        else if(!strcmp(nm,"SOPR")){A_SOPR=ad;continue;} else if(!strcmp(nm,"ALTRET")){ALT_RET=ad;continue;}
        else if(!strcmp(nm,"ENTRY")){ent=ad;continue;}
        else if(!strcmp(nm,"XX21")){A_XX21=ad;continue;}
        else if(!strcmp(nm,"GSTASH")){A_GSTASH_H=ad;continue;}
        else if(!strcmp(nm,"IKNS")){ A_IKNS=ad; if(pg<0){for(int i=0;i<64;i++)IKNS[i]=zrd(ad+i);} else {for(int i=0;i<64;i++)IKNS[i]=stock?(pg<3?cpc.ram[4+pg][ad-0x4000+i]:cpc.ram[7][ad-0xC000+i]):cpc.ram[4+4*pg+3][ad-0xC000+i];} continue;}
        else {fprintf(stderr,"hook? %s\n",nm);continue;}
        if(pg>=0) hookseg[pg][ad]=id; else hookfix[ad]=id;
    }
    fclose(hf);
    /* regions: name bbc len z80 */
    snprintf(p,sizeof p,"%sregions.txt",OUT); FILE*rf=fopen(p,"r"); unsigned b,l,zz; snaplen=0;
    while(fscanf(rf,"%7s %x %x %x",reg_name[nreg],&b,&l,&zz)==4){reg_b[nreg]=b;reg_n[nreg]=l;reg_z[nreg]=zz;snaplen+=l;nreg++;}
    fclose(rf);
    excl=calloc(65536,1);
    snprintf(p,sizeof p,"%sexcl.json",REF); size_t en; char*ej=slurp(p,&en); ej[en]=0;
    for(char*q=ej;*q;){ if(isdigit((unsigned char)*q)){ long v=strtol(q,&q,10); if(v<65536) excl[v]=1; } else q++; }
    livestride=(snaplen+7)/8;
    if(getenv("LIVE")&&*getenv("LIVE")){ livem=slurp(getenv("LIVE"),&liven);
        if(!livem||liven%livestride){ fprintf(stderr,"LIVE %s: bad mask file (%zu bytes, stride %d)\n",getenv("LIVE"),liven,livestride); exit(1); }
        poison=getenv("POISON")&&atoi(getenv("POISON")); if(poison>1) prng=poison;
        fprintf(stderr,"LIVE %s: %zu iterations%s\n",getenv("LIVE"),liven/livestride,poison?", POISON":""); }
    else if(getenv("POISON")&&atoi(getenv("POISON"))){ fprintf(stderr,"POISON needs LIVE\n"); exit(1); }
    snprintf(p,sizeof p,"%sevents.txt",REF); evf=fopen(p,"r");
    shotraw=getenv("SHOTRAW")&&atoi(getenv("SHOTRAW"));
    if(getenv("SHOTMS")){ char*q=getenv("SHOTMS"); while(*q&&nshotms<64){ shotms[nshotms++]=strtol(q,&q,10); if(*q==',') q++; else break; } shotnext(); }
    snprintf(p,sizeof p,"%ssnaps.bin",REF); snf=fopen(p,"rb");
    snprintf(p,sizeof p,"%sscreens.txt",REF); scf=fopen(p,"r");
    if(getenv("PLAY")){ playmode=1; char*q=getenv("PLAY"); /* ms:key:hold,... (key: a character, or #hh: chips' key code, e.g. #fa for f0) */
        while(q&&*q){ long t=strtol(q,&q,10); q++; int c=*q++; if(c=='#') c=(int)strtol(q,&q,16); if(*q==':'){ q++; long h=strtol(q,&q,10); pkt[pkn]=t;pkc[pkn++]=c; pkt[pkn]=t+h;pkc[pkn++]=-c; } if(*q==',')q++; } }
    if(getenv("WCODE")) wcode=1; if(getenv("INV")) invchk=1;
    if(getenv("PROF")) profs=calloc(8*65536,4);
    proffl=getenv("PROFFLIGHT")&&atoi(getenv("PROFFLIGHT"));   /* PROF/PROFCNT over flight iterations only (as the NOPs/iter figure) */
    if(getenv("DSTORE")){ dsw=calloc(8*65536,4); dsd=calloc(8*65536,4); dsrd=calloc(8*65536,4); dsri=calloc(8*65536,4); }
    if(getenv("PROFCNT")) profc=calloc(8*65536,4);
    if(getenv("RPROF")) rprof=calloc(8*65536,4);
    if(getenv("WPROF")) wprof=calloc(8*65536,4);
    if(getenv("SMAP")) smap=calloc(2,16384);
    if(getenv("XCFG")) xcfg=calloc(8*65536,1);
    if(getenv("SCRPC")) scrpc=calloc(8*65536,1);
    if(getenv("BANKW")) bankw=calloc(8*65536,4);
    if(getenv("WLOG")) wlog=strtol(getenv("WLOG"),0,16);
    if(getenv("WATCH")) watch=strtol(getenv("WATCH"),0,16);
    if(getenv("CMP")){
        snprintf(p,sizeof p,"%slmap.txt",OUT); FILE*mf=fopen(p,"r"); unsigned za,ba,lv; int sg;
        lmap_fix=calloc(65536,2); lliv_fix=calloc(65536,1);
        for(int i=0;i<8;i++){lmap_seg[i]=calloc(0x10000,2);lliv_seg[i]=calloc(0x10000,1);}
        while(fscanf(mf,"%x %d %x %x",&za,&sg,&ba,&lv)==4){ if(sg<0){if(!lmap_fix[za]){lmap_fix[za]=ba;lliv_fix[za]=lv;}} else if(!lmap_seg[sg][za]){lmap_seg[sg][za]=ba;lliv_seg[sg][za]=lv;} }
        fclose(mf); trc=slurp(getenv("CMP"),&trcn); cmpon=1;
        if(getenv("CMPFROM")){cmpfrom=atoi(getenv("CMPFROM"));cmpon=0;}
        { char wp2[1100]; snprintf(wp2,sizeof wp2,"%s.w",getenv("CMP")); wrc=slurp(wp2,&wrn); }
        A_ZIRQ=strtol(getenv("ZIRQ"),0,16); A_ZIRQ9=strtol(getenv("ZIRQ9"),0,16);
    }
#ifdef AGENT
    if(getenv("AGENT")){ amode=1; maxit=atoi(getenv("AGENT")); char q[700]; const char*D=getenv("AOUT");
        snprintf(q,sizeof q,"%s/events.txt",D); aev=fopen(q,"w"); snprintf(q,sizeof q,"%s/snaps.bin",D); asn=fopen(q,"wb"); snprintf(q,sizeof q,"%s/screens.txt",D); asc=fopen(q,"w");
        setenv("FORCE_SOLID","1",1);
        cq_reset(); memset(&aio,0,sizeof aio); memcpy(aview,cpc.ram[0],0x1F1E); aio.ram=aview; aio.hold=a_hold; aio.tap=a_tap; aio.analogue=a_an; aio.log=a_log; aio.note=a_note; aio.machine=3;
        if(getenv("REPLAY")){ arep=fopen(getenv("REPLAY"),"r"); if(!arep){ fprintf(stderr,"no %s\n",getenv("REPLAY")); exit(1); } }
        else { a_env(); player_init(&aio); anext=(uint64_t)askew*80000; }
        evf=0; snf=0; scf=0;
        A_GSTASH=A_GSTASH_H; if(!A_GSTASH) fprintf(stderr,"(no GSTASH in hooks.txt: buffer 0 always compared)\n"); if(getenv("AGATE")) agate=atoi(getenv("AGATE"));
        A_ZMOTOFF=symval(OUT,"zmotoff"); A_ZIRQJ=symval(OUT,"zirqj"); A_KZIRQC=symval(OUT,"kzirqc");
        discfix=getenv("DISCFIX")&&atoi(getenv("DISCFIX")) && A_ZMOTOFF && A_ZIRQJ && A_KZIRQC;
        if(getenv("DISCFIX")&&atoi(getenv("DISCFIX"))&&!discfix) fprintf(stderr,"(no disc fix: zmotoff %x zirqj %x kzirqc %x)\n",A_ZMOTOFF,A_ZIRQJ,A_KZIRQC); }
#endif
    if(getenv("DISK")){ size_t dn; void*dd=slurp(getenv("DISK"),&dn); if(!cpc_insert_disc(&cpc,(chips_range_t){dd,dn})) fprintf(stderr,"bad disc\n"); }
    /* start */
    if(getenv("BOOT")&&atoi(getenv("BOOT"))){ booting=1; bootent=ent; bootimg=malloc(0x20000); for(int k=0;k<8;k++) memcpy(bootimg+k*0x4000,cpc.ram[k],0x4000);
        memset(cpc.ram,0,sizeof cpc.ram); bootkeys=getenv("BOOTKEYS")?getenv("BOOTKEYS"):"run\"elite\r";
        if(!getenv("DISK")) fprintf(stderr,"BOOT needs DISK\n"); }
    else {
    cpc.ga.regs.config=AM40010_CONFIG_LROMEN|AM40010_CONFIG_HROMEN|1;
    cpc.ga.ram_config=0;
    cpc.ga.bankswitch_cb(cpc.ga.ram_config,cpc.ga.regs.config,cpc.ga.rom_select,cpc.ga.user_data);
    if(getenv("INITDUMP")){ FILE*f=fopen(getenv("INITDUMP"),"wb"); for(int k=0;k<8;k++) fwrite(cpc.ram[k],1,0x4000,f); fclose(f);   /* the starting image (banks 0-7) and the entry: tools/mkgame.py */
        fprintf(stderr,"INITDUMP entry %04x\n",ent); return 0; }
    cpc.pins=z80_prefetch(&cpc.cpu,(uint16_t)ent);
    }
#ifdef AGENT
#endif
    uint64_t lim=(uint64_t)(getenv("MAXS")?atof(getenv("MAXS")):3000)*1000000ull;
    uint64_t us=0;
    while(!stopped&&us<lim){cpc_exec(&cpc,1000);us+=1000;}
    if(getenv("TAIL")) for(int i=0;i<atoi(getenv("TAIL"));i++){int j=(ringp-atoi(getenv("TAIL"))+i)&255; fprintf(stderr,"T %04x c%02x a%02x f%02x bc%04x de%04x hl%04x sp%04x\n",ring[j].pc,ring[j].cfg,ring[j].a,ring[j].f,ring[j].bc,ring[j].de,ring[j].hl,ring[j].sp);}
    if(profs){FILE*f=fopen(getenv("PROF"),"wb"); fwrite(profs,4,8*65536,f); fclose(f);}
    if(dsw){char q[700]; snprintf(q,sizeof q,"%s.w",getenv("DSTORE")); FILE*f=fopen(q,"wb"); fwrite(dsw,4,8*65536,f); fclose(f); snprintf(q,sizeof q,"%s.d",getenv("DSTORE")); f=fopen(q,"wb"); fwrite(dsd,4,8*65536,f); fclose(f); snprintf(q,sizeof q,"%s.r",getenv("DSTORE")); f=fopen(q,"wb"); fwrite(dsrd,4,8*65536,f); fwrite(dsri,4,8*65536,f); fclose(f);}
    if(smap){FILE*f=fopen(getenv("SMAP"),"wb"); fwrite(smap,1,2*16384,f); fclose(f);}
    if(scrpc){FILE*f=fopen(getenv("SCRPC"),"wb"); fwrite(scrpc,1,8*65536,f); fclose(f);}
    if(bankw){FILE*f=fopen(getenv("BANKW"),"wb"); fwrite(bankw,4,8*65536,f); fclose(f);}
    if(xcfg){FILE*f=fopen(getenv("XCFG"),"wb"); fwrite(xcfg,1,8*65536,f); fclose(f);}
    if(rprof){FILE*f=fopen(getenv("RPROF"),"wb"); fwrite(rprof,4,8*65536,f); fclose(f);}
    if(wprof){FILE*f=fopen(getenv("WPROF"),"wb"); fwrite(wprof,4,8*65536,f); fclose(f);}
    if(profc){FILE*f=fopen(getenv("PROFCNT"),"wb"); fwrite(profc,4,8*65536,f); fclose(f);}
    if(getenv("DISCOUT")&&cpc.fdd.data_size){ FILE*f=fopen(getenv("DISCOUT"),"wb"); if(f){ fwrite(cpc.fdd.data,1,cpc.fdd.data_size,f); fclose(f);} }   /* the data disc as the run left it (saves) */
    if(getenv("DUMPSEG")){ FILE*f=fopen(getenv("DUMPSEG"),"wb"); fwrite(cpc.ram[getenv("BLK")?atoi(getenv("BLK")):7],1,0x4000,f); fclose(f);}
    fprintf(stderr,"crtc r4=%d r6=%d r7=%d r12=%02x row=%d\n",cpc.crtc.reg[4],cpc.crtc.reg[6],cpc.crtc.reg[7],cpc.crtc.reg[12],cpc.crtc.r_ctr);
    fprintf(stderr,"end: iter %d tt100 %d emulated %.2fs pc=%04x cfg=%02x sp=%04x\n",iter,tt100,ticks/4e6,cpc.cpu.pc,cpc.ga.ram_config,cpc.cpu.sp);
    if(livem) fprintf(stderr,"live: %ld dead byte-compares skipped, %ld bytes poisoned\n",liveskip,poisoned);
#ifdef AGENT
    if(amode) fprintf(stderr,"disc commands: %ld\n",ndisc);
#endif
    if(nzxlhi) fprintf(stderr,"ZXLHI: %ld zxl calls with a pointer at &C000+\n",nzxlhi);
    if(flightIters) fprintf(stderr,"flight: %d iters, %.0f NOPs/iter, %.3f it/s\n",flightIters,(double)flightTicks/flightIters/4,4e6/((double)flightTicks/flightIters));
    return 0;
}
