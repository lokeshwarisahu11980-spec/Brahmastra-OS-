// Aether fbdev splash. No input devices, password handling or network access.
#include <linux/fb.h>
#include <linux/vt.h>
#include <linux/kd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <stdint.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t done;
static void stop(int sig){ (void)sig; done=1; }
static double now(void){
 struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
 return t.tv_sec+t.tv_nsec*1e-9;
}
static double clamp(double x){return fmin(1,fmax(0,x));}
static double ease(double t){t=clamp(t); return t*t*(3-2*t);}
static int w,h,stride;
static uint32_t *pixels;
static double unit;
static int motion;
static double curves[4][1024];
// Monotone cubic segments of shell/aether.svg, sampled once in viewBox space.
static void init_logo(void){
 static const int p[4][8]={
  {12,66,36,26,46,62,83,41},{12,66,48,54,66,78,83,41},
  {20,73,49,57,52,80,79,58},{20,73,39,68,57,89,79,58}};
 for(int i=0;i<4;i++){
  const int *v=p[i];
  for(int j=0;j<4096;j++){
   double t=j/4095.,s=1-t;
   int x=round(10*(s*s*s*v[0]+3*s*s*t*v[2]+3*s*t*t*v[4]+t*t*t*v[6]));
   curves[i][x]=s*s*s*v[1]+3*s*s*t*v[3]+3*s*t*t*v[5]+t*t*t*v[7];
  }
 }
}
static uint32_t rgb(double r,double g,double b,double a){
 return ((unsigned)(a*r)<<16)|((unsigned)(a*g)<<8)|(unsigned)(a*b);
}
static void logo(double a){
 double scale=unit*(.93+.07*a),aa=1/scale;
 int r=ceil(120*unit);
 for(int j=-r;j<r;j++)for(int i=-r;i<r;i++){
  double x=(i+.5)/scale,y=(j+.5)/scale;
  double dx=fmax(fabs(x)-19,0),dy=fmax(fabs(y)-19,0);
  double edge=clamp(.5+(28-sqrt(dx*dx+dy*dy))/aa);
  double halo=exp(-(x*x+y*y)/3400)*clamp((116-fmax(fabs(x),fabs(y)))/23);
  double ink=clamp(.5+(14-hypot(x-7,y+15))/aa);
  int k=round((x+48)*10);
  if(k>=0 && k<1024)for(int b=0;b<=2;b+=2){
   double top=curves[b][k],bot=curves[b+1][k];
   if(bot>top)ink=fmax(ink,clamp(.5+fmin(y+48-top,bot-y-48)/aa));
  }
  double light=clamp(.5-(x*.32+y)/122);
  double mint=edge*(1-ink),deep=edge*ink,glow=halo*(1-edge);
  pixels[(h/2+j)*stride+w/2+i]=rgb(
   mint*(129+61*light)+deep*22+glow*14,
   mint*(213+36*light)+deep*70+glow*39,
   mint*(201+25*light)+deep*75+glow*36,a);
 }
}
static void indicator(double t,double a,double progress){
 int r=ceil(13*unit),cy=h/2+round(105*unit);
 double phase=2*M_PI*(fmod(t,1.16)/1.16-.25);
 for(int j=-r;j<r;j++)for(int i=-r;i<r;i++){
  double d=fabs(hypot(i+.5,j+.5)-9*unit);
  double arc=motion?fmod(atan2(j+.5,i+.5)-phase+4*M_PI,2*M_PI)/(2*M_PI):.75;
  double intensity=clamp(unit+0.5-d)*(.12+.88*ease((arc-.18)/.82));
  pixels[(cy+j)*stride+w/2+i]=rgb(179,250,232,a*intensity);
 }
 if(progress<0)return;
 int length=round(178*unit),radius=fmax(1,round(1.65*unit));
 cy=h/2+round(144*unit);
 for(int j=-radius;j<radius;j++)for(int i=0;i<length;i++){
  double dist=fmax(0,fabs(i+.5-length*.5)-length*.5+radius);
  double mask=clamp(radius+.5-hypot(dist,j+.5));
  double fill=clamp(length*progress-i);
  pixels[(cy+j)*stride+w/2+i-length/2]=rgb(40+131*fill,52+185*fill,53+161*fill,a*mask);
 }
}
static void clear_screen(void){
 for(int y=0;y<h;y++)memset(pixels+y*stride,0,w*4);
}
static int visible(int tty){
 struct vt_stat vt; int mode;
 return !ioctl(tty,VT_GETSTATE,&vt) && vt.v_active==1 &&
        !ioctl(tty,KDGETMODE,&mode) && mode==KD_TEXT;
}
static double progress(void){
 struct stat st;
 long long size=0,readbytes=0; int pid=0;
 FILE *file=fopen("/run/aether-progress","r");
 if(!file)return -1;
 int n=fscanf(file,"%lld %d",&size,&pid); fclose(file);
 if(n!=2 || size<=0)return -1;
 if(pid>0){
  char path[64]; snprintf(path,sizeof path,"/proc/%d/io",pid);
  file=fopen(path,"r"); if(!file)return 1;
  if(fscanf(file,"rchar: %lld",&readbytes)!=1)readbytes=0;
  fclose(file);
  return .5+.5*clamp((double)readbytes/size);
 }
 return stat("/verified/aether.sfs",&st)?0:.5*clamp((double)st.st_size/size);
}
int main(int argc,char **argv){
 const char *mode=argc>1?argv[1]:"boot";
 motion=access("/etc/aether/reduced-motion",F_OK)!=0;
 init_logo();
#ifdef RENDER_TEST
 w=atoi(argv[2]); h=atoi(argv[3]); stride=w;
 pixels=calloc((size_t)h*w,4);
 unit=fmin(w,h)/790.;
 logo(1); indicator(1.42,1,.61);
 fwrite(pixels,4,w*h,stdout); free(pixels); return 0;
#endif
 int tty=open("/dev/tty1",O_RDWR|O_NOCTTY),fb=open("/dev/fb0",O_RDWR);
 struct fb_var_screeninfo v; struct fb_fix_screeninfo f;
 if(!visible(tty)||ioctl(fb,FBIOGET_VSCREENINFO,&v)||ioctl(fb,FBIOGET_FSCREENINFO,&f)
    ||v.bits_per_pixel!=32||v.red.offset!=16||v.green.offset!=8||v.blue.offset
    ||v.xoffset||v.yoffset||v.xres<320||v.yres<240||v.xres>8192||v.yres>8192
    ||f.line_length%4||f.line_length<4*v.xres||(uint64_t)f.line_length*v.yres>f.smem_len)return 1;
 w=v.xres; h=v.yres; stride=f.line_length/4; unit=fmin(w,h)/790.;
 pixels=mmap(NULL,f.smem_len,PROT_READ|PROT_WRITE,MAP_SHARED,fb,0);
 if(pixels==MAP_FAILED)return 1;
 signal(SIGTERM,stop); signal(SIGINT,stop);
 dprintf(tty,"\033[2J\033[H\033[?25l");
 clear_screen();
 int early=!strcmp(mode,"boot"),service=!strcmp(mode,"services");
 int fps=sysconf(_SC_NPROCESSORS_ONLN)<=3?30:60;
 double start=now(),last=-1,fade=-1,level=0,bar=-1,next=0;
 while(!done && visible(tty)){
  double frame=now(),t=frame-start;
  if(!strcmp(mode,"sysinit") && access("/dev/aether-handoff",F_OK)==0)return 0;
  if(service && access("/dev/aether-ready",F_OK)==0 && fade<0)fade=t;
  if(t>300 || (fade>=0 && (!motion||t-fade>.19)))break;
  level=motion?ease(t/.68):1;
  if(fade>=0)level*=1-ease((t-fade)/.19);
  if(early && t>=next){bar=progress(); next=t+.08;}
  if(last!=level){logo(level);last=level;}
  indicator(t,level*(motion?ease((t-.36)/.35):1),bar);
  double left=(motion?1./fps:.12)-(now()-frame);
  if(left>0)usleep(left*1e6);
 }
 if(visible(tty))clear_screen();
 dprintf(tty,"\033[?25h");
 return 0;
}
