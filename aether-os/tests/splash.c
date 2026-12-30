// gcc -O2 tests/splash.c -lm -o /tmp/check-splash && /tmp/check-splash
#define main native_main
#include "../security/splash.c"
#undef main
#include <assert.h>

static uint64_t ring(void){
 uint64_t hash=0;
 for(int j=round(92*unit);j<118*unit;j++)
  for(int i=-13*unit;i<13*unit;i++)
   hash=hash*65599+pixels[(h/2+j)*stride+w/2+i];
 return hash;
}
int main(void){
 const int screens[][2]={{320,240},{1280,800},{1920,1080},{2560,1440},{3840,2160},{1024,1366},{3440,1440}};
 init_logo();
 for(size_t i=0;i<sizeof screens/sizeof screens[0];i++){
  stride=w=screens[i][0];h=screens[i][1];unit=fmin(w,h)/790.;
  pixels=calloc(w*h,4);assert(pixels);
  logo(0);assert(!pixels[h/2*w+w/2]);
  logo(1);assert(pixels[h/2*w+w/2]);
  for(int j=0;j<2;j++){
   motion=j;
   indicator(31,1,.25);
   uint64_t before=ring();
   indicator(31.25,1,.75);
   assert((before!=ring())==motion);
   assert(pixels[(h/2+(int)round(144*unit))*w+w/2]>0x606060);
  }
  clear_screen();
  for(int j=0;j<w*h;j++)assert(!pixels[j]);
  free(pixels); printf("%dx%d OK\n",w,h);
 }
}
