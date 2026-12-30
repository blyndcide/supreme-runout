#include "catalog.hpp"
#include "demo.hpp"
#include <SDL2/SDL.h>
#include <cmath>
extern "C" {
 int TTF_Init(); void TTF_Quit(); void* TTF_OpenFont(const char*,int);void TTF_CloseFont(void*);
 SDL_Surface *TTF_RenderUTF8_Blended(void*,const char*,SDL_Color);
 SDL_Surface *IMG_Load(const char*);
}
static SDL_Surface* page;
static void *big,*small,*coreName,*caption;
const unsigned ink=0x0a1321, white=0xf3f4ec, gold=0xffbb38,cyan=0x57e3ce;
void box(int x,int y,int w,int h,unsigned rgb){SDL_Rect r{x,y,w,h};SDL_FillRect(page,&r,0xff000000|rgb);}
SDL_Rect picture(SDL_Surface* src,int cx,int cy,int mw,int mh,bool shrink=false){
 if(!src)return {};
 double scale=min(double(mw)/src->w,double(mh)/src->h);if(shrink)scale=min(scale,1.0);
 int w=max(1,int(scale*src->w)),h=max(1,int(scale*src->h));SDL_Rect r{cx-w/2,cy-h/2,w,h};
 SDL_BlitScaled(src,nullptr,page,&r);SDL_FreeSurface(src);return r;
}
void text(const string& s,int x,int y,int width,int height,unsigned color){
 SDL_Color c{Uint8(color>>16),Uint8(color>>8),Uint8(color),255};
 void* font=height<=21?caption:height<=27?coreName:height<=32?small:big;
 picture(TTF_RenderUTF8_Blended(font,s.c_str(),c),x,y,width,height,true);
}
// Use the existing menu surface. Nothing stays resident during gameplay.
static void disc(int x,int y,int radius,unsigned color){
 int w=radius;
 for(int dy=0;dy<=radius;++dy){
  while(w*w+dy*dy>radius*radius)--w;
  box(x-w,y+dy,2*w+1,1,color);
  if(dy)box(x-w,y-dy,2*w+1,1,color);
 }
}
// Small cabinet and console symbols, drawn directly on the menu surface.
static void icon(const string& kind,int x,int y,unsigned bg){
 auto rect=[&](int dx,int dy,int w,int h,unsigned c){box(x+dx,y+dy,w,h,c);};
 auto dot=[&](int dx,int dy,int r,unsigned c){disc(x+dx,y+dy,r,c);};
 if(kind=="fbneo"){
  rect(-24,10,48,12,white);rect(-20,22,40,4,0x8298ad);
  rect(-12,-9,6,19,white);dot(-9,-13,11,0xff5b55);dot(-12,-16,3,white);
  rect(4,4,8,6,gold);rect(15,4,8,6,cyan);
 }else if(kind=="dreamcast"){
  for(int i=0;i<140;i++){
   double a=i*0.081,r=25-i*0.16;
   dot(int(r*cos(a)),int(r*sin(a)),3,0xff7138);
  }
 }else if(kind=="mame2003"){
  rect(-20,-26,40,51,0x61b9ff);rect(-15,-22,30,5,white);
  rect(-15,-13,30,20,ink);rect(-10,-9,20,12,0x32618e);
  rect(-23,6,46,8,white);rect(-6,16,12,9,ink);
  rect(-14,1,3,6,ink);dot(-13,0,3,0xff5353);rect(8,3,7,4,gold);
 }else if(kind=="n64"){
  rect(-23,-22,13,44,0x42d981);rect(10,-22,13,44,0x4a9bff);
  for(int i=0;i<44;i++)rect(-23+33*i/43,i-22,13,1,0xffcd44);
  rect(-23,-25,13,4,0x82f7bd);rect(10,-25,13,4,0xff5950);
 }else if(kind=="ps1"){
  for(int d:{-1,1}){dot(15*d,-3,13,white);dot(20*d,10,9,white);}
  rect(-19,-11,38,20,white);rect(-23,-5,15,5,ink);rect(-18,-10,5,15,ink);
  dot(10,-3,3,0xaa5b9e);dot(22,-3,3,0xf34743);dot(16,-9,3,0x009075);dot(16,3,3,0x276bd6);
 }else if(kind=="psp"){
  dot(-17,0,14,white);dot(17,0,14,white);rect(-18,-15,36,31,white);
  rect(-17,-12,34,24,ink);rect(-14,-9,28,18,0x5293be);
  rect(-28,-2,10,4,ink);rect(-25,-5,4,10,ink);dot(22,3,2,ink);dot(26,-2,2,ink);
 }else{
  for(int i=0;i<8;i++)dot(int(20*cos(i*0.7854)),int(20*sin(i*0.7854)),6,0xb3bfd1);
  dot(0,0,21,0xb3bfd1);dot(0,0,10,bg);
 }
}
static constexpr SDL_Rect attractToggle{954,964,294,56};
void draw(bool enabled){
 const auto& group=groups[current];
 const auto& g=games[group.index()];
 constexpr int cx=750,cy=460,coverW=1000,coverH=752;
 constexpr unsigned muted=0x9fb3c9,line=0x30455d;
 box(0,0,1280,1024,ink);
 for(int i=0;i<8;i++)for(int j=0;j<2;j++)if((i+j)%2==0)box(25+i*12,22+j*12,12,12,white);
 text("SUPREME RUNOUT",264,34,248,31,white);
 box(406,20,2,28,line);
 text("GAME SELECT",522,34,191,25,cyan);
 int total=games.size()-2;
 text(to_string(total)+(total==1?" GAME":" GAMES"),1171,34,168,26,white);
 box(24,65,1232,2,line);
 for(int i=0;i<int(groups.size());++i){
  const auto& row=groups[i];
  int y=139+i*125;
  bool active=i==current;
  unsigned bg=active?0x233c52:0x121f31;
  box(24,y-59,192,118,bg);
  if(active)box(24,y-59,5,118,gold);
  icon(row.folder,120,y-25,bg);
  text(row.label,120,y+17,180,row.folder=="n64"?21:27,active?gold:white);
  text(row.system,120,y+42,174,21,active?white:muted);
 }
 // Reserve the full stage for the selected cover. Fit both wide wraps
 // and portrait flyers without cropping or stretching either format.
 for(int y=-380;y<380;y+=4)box(cx-510,cy+y,1020,4,ink+(380-abs(y))/22*0x010202);
 auto img=g.art.empty()?nullptr:IMG_Load(g.art.c_str());
 bool hasCover=img!=nullptr;
 int frameX=coverW/2+6,frameY=coverH/2+6;
 if(img){
  SDL_Rect art=picture(img,cx,cy,coverW,coverH);
  frameX=art.w/2+6;
  frameY=art.h/2+6;
 }
 else if(g.rom.empty()){
  for(int i=0;i<group.count;i++){
   int x=cx-235+i*470;
   bool active=i==group.offset;
   const auto& item=games[group.first+i];
   unsigned bg=active?0x233c52:ink;
   box(x-222,cy-110,444,180,bg);
   if(active)box(x-222,cy+64,444,6,gold);
   icon(item.core=="stock"?"mame2003":"system",x,cy-53,bg);
   text(item.title,x,cy+19,414,36,active?gold:muted);
  }
  text("<",cx-235,cy+142,30,32,cyan);
  text("Turn the wheel to choose",cx,cy+142,416,30,white);
  text(">",cx+235,cy+142,30,32,cyan);
 }
 else{
  icon(group.folder,cx,cy-66,ink);
  text(g.title,cx,cy+12,740,60,white);
  text(group.label,cx,cy+88,660,30,cyan);
 }
 for(int d:{-1,1})for(int v:{-1,1}){
  box(cx+d*frameX-(d>0?29:0)-2,cy+v*frameY-2,33,4,gold);
  box(cx+d*frameX-2,cy+v*frameY-(v>0?29:0)-2,4,33,gold);
 }
 if(g.rom.empty())text(g.core=="stock"?"Return to factory games":"Open emulator settings",cx,876,992,38,white);
 else if(hasCover)text(g.title,cx,876,1000,51,white);
 else text(group.system,cx,876,992,40,white);
 box(244,909,1012,2,line);
 if(!statusText.empty())text(statusText,cx,932,1000,27,cyan);
 else{
  text(to_string(group.offset+1)+" / "+to_string(group.count),cx,932,134,27,gold);
  if(group.count>2){
   text("<",258,932,24,28,cyan);
   text(games[group.index(-1)].title,466,932,369,26,muted);
  }
  if(group.count>1 && !g.rom.empty()){
   text(games[group.index(1)].title,1034,932,369,26,muted);
   text(">",1242,932,24,28,cyan);
  }
 }
 box(24,960,1232,2,line);
 text("SHIFTER",111,992,139,28,gold);text("Core",235,992,91,28,white);
 box(311,977,2,30,line);
 text("WHEEL",409,992,122,28,gold);text(g.rom.empty()?"Select":"Game",540,992,109,28,white);
 box(630,977,2,30,line);
 text("START",723,992,112,28,gold);text(g.rom.empty()?"Open":"Play",843,992,94,28,white);
 box(931,977,2,30,line);
 disc(980,992,13,0xffd42b);text("ATTRACT",1080,992,134,28,white);
 text(enabled?"ON":"OFF",1200,992,74,28,enabled?cyan:muted);
}
// A moving wheel or pedal can send small changes even with nobody playing.
static bool activity(const SDL_Event& e){
 static int baseline[6]={};
 if(e.type==SDL_JOYAXISMOTION){
  unsigned axis=e.jaxis.axis;
  if(axis!=0 && axis!=2 && axis!=5)return false;
  if(abs(int(e.jaxis.value)-baseline[axis])<2600)return false;
  baseline[axis]=e.jaxis.value;
  return true;
 }
 return e.type==SDL_JOYBUTTONDOWN || e.type==SDL_JOYBUTTONUP || e.type==SDL_JOYHATMOTION ||
        e.type==SDL_KEYDOWN || e.type==SDL_KEYUP || e.type==SDL_MOUSEBUTTONDOWN;
}
static constexpr unsigned panel=0x222832;
static constexpr int exitCenter=328,remapCenter=950,spacing=117;
enum Press { Music=1, Back=2, Start=4 };
struct HintButton {int x,y;Press action;};
static constexpr HintButton buttons[]={
 {exitCenter-spacing,550,Music},{exitCenter+spacing,550,Back},
 {remapCenter-spacing,562,Start},{remapCenter+spacing,509,Music}
};
static void notes(int x,int y){
 for(int i=0;i<34;i++)box(x+i,y-i*12/34,1,12,white);
 box(x,y,6,35,white);box(x+28,y-10,6,36,white);
 disc(x-3,y+35,9,white);disc(x+25,y+25,9,white);
}
static void backArrows(int x){
 for(int offset:{-23,23})for(int i=0;i<42;i++){
  int h=25*i/41;
  box(x+offset+i-20,398-h,1,2*h+1,white);
 }
}
static SDL_Rect button(HintButton b,bool down){
 int x=b.x,y=b.y;
 bool music=b.action==Music,start=b.action==Start;
 unsigned rim=music?0xffc009:start?0x04c653:0xff7614;
 unsigned dark=music?0xa56803:start?0x00742e:0xab3a06;
 unsigned light=music?0xffec79:start?0x7aff95:0xffb64c;
 unsigned face=music?0xffda56:start?0x12dc50:0xff9b43;
 unsigned pressed=music?0xfff6bd:start?0xafffc0:0xffd9a0;
 SDL_Rect area{x-102,y-100,204,204};
 box(area.x,area.y,area.w,area.h,panel);
 disc(x,y+10,87,0x0c1016);
 if(down){disc(x,y+2,99,dark);disc(x,y+2,94,light);}
 disc(x,y+2,86,dark);disc(x,y,83,rim);disc(x,y-2,79,light);
 disc(x,y,76,rim);disc(x,y+3,68,dark);disc(x,y+5,65,light);
 disc(x,y+2,62,dark);disc(x,y+(down?9:0),55,face);
 disc(x,y+(down?11:2),52,down?pressed:face);
 disc(x-47,y-46,5,light);disc(x-39,y-53,3,light);
 return area;
}
// Update the existing texture in place. No frame list or animation thread.
static bool updateArea(SDL_Texture* tex,SDL_Rect r){
 if(!tex)return true; // software preview
 auto pixels=static_cast<Uint8*>(page->pixels)+r.y*page->pitch+4*r.x;
 return SDL_UpdateTexture(tex,&r,pixels,page->pitch)==0;
}
static int presses(int frame){
 // Both shortcuts hold Music. Tap Back twice on the left, Start once on the right.
 int state=frame>=3&&frame<17?Music:0;
 if((frame>=6&&frame<9)||(frame>=12&&frame<15))state|=Back;
 if(frame>=8&&frame<12)state|=Start;
 return state;
}
static bool animate(SDL_Texture* tex,int frame,int last){
 for(int i=0;i<10;i++){
  int age=(frame+10-i)%10;
  box(443+40*i,142,34,9,age==0?white:age==1?cyan:age==2?0x328e87:0x263b4c);
 }
 if(!updateArea(tex,{443,142,394,9}))return false;
 int state=presses(frame),changed=last<0?(Music|Back|Start):state^presses(last);
 for(auto b:buttons)
  if((changed&b.action)&&!updateArea(tex,button(b,state&b.action)))return false;
 return true;
}
static void loading(){
 box(0,0,1280,1024,ink);
 for(int x:{262,918})for(int i=0;i<5;i++)for(int j=0;j<2;j++)
  if((i+j)%2==0)box(x+20*i,57+20*j,20,20,white);
 text("LOADING",640,77,510,88,white);
 box(70,219,451,3,0x344456);box(759,219,451,3,0x344456);
 text("IN GAME",640,220,203,51,white);
 box(639,284,2,690,0x344456);
 for(int c:{exitCenter,remapCenter}){
  bool exit=c==exitCenter;
  int l=c-spacing,r=c+spacing;
  text(exit?"TO EXIT":"TO REMAP CONTROLS",c,304,524,43,cyan);
  for(int x:{c-214,c+214})for(int y:{375,677})disc(x,y,27,panel);
  box(c-214,348,428,356,panel);box(c-241,375,482,302,panel);
  int music=exit?l:r,other=exit?r:l;
  int top=exit?377:363;
  if(exit){notes(music-36,top);notes(music+6,top+20);}else notes(music-12,top);
  if(exit)backArrows(other);else text("START",other,678,170,38,white);
  int mid=exit?550:534;box(c-12,mid-2,24,5,white);box(c-2,mid-12,5,25,white);
  text("HOLD",music,739,195,40,white);text(exit?"TAP TWICE":"PRESS",other,739,214,40,white);
  text("YELLOW MUSIC",music,780,202,28,0xffd42b);
  text(exit?"LEFT ORANGE":"GREEN START",other,780,198,28,exit?0xff8b38:0x48ea72);
 }
 box(690,815,520,2,0x344456);
 text("Quick Menu  >  Controls  >  Port 1 Controls",950,866,566,32,white);
 text("Changes take effect immediately",950,925,548,28,0xadc1d5);
 text("and are saved on exit.",950,960,548,28,0xadc1d5);
}
int main(int argc,char**argv){
 string mode=argc>1?argv[1]:"";string root=argc>2?argv[2]:"/mnt/roms";catalog(root);
 if(mode=="--list")return listing();
 string last;getline(ifstream("/run/openroad-last"),last);
 for(size_t i=0;i<games.size();i++)if((games[i].rom.empty()?games[i].core:games[i].rom)==last)selectGame(i);
 if(argc>3&&(mode=="--preview"||mode=="--test"))selectGame(atoi(argv[3]));
 bool preview=mode=="--preview"||mode=="--loading-preview",test=mode=="--test";
 SDL_Window* window=nullptr;SDL_Renderer* renderer=nullptr;SDL_Texture* tex=nullptr;SDL_Joystick* stick=nullptr;
 if(!preview&&!test){
  if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_JOYSTICK)<0){cerr<<SDL_GetError();return 2;}
  SDL_ShowCursor(SDL_DISABLE);
  window=SDL_CreateWindow("Supreme Runout",0,0,1280,1024,SDL_WINDOW_FULLSCREEN_DESKTOP);
  if(window)renderer=SDL_CreateRenderer(window,-1,0);
  if(renderer)tex=SDL_CreateTexture(renderer,SDL_PIXELFORMAT_ARGB8888,SDL_TEXTUREACCESS_STREAMING,1280,1024);
  if(!tex){cerr<<SDL_GetError();return 2;}
  if(SDL_NumJoysticks()>0)stick=SDL_JoystickOpen(0);
  SDL_JoystickEventState(SDL_ENABLE);
 }
 if(TTF_Init()!=0)return 2;
 big=TTF_OpenFont("menu.ttf",68);small=TTF_OpenFont("menu.ttf",28);
 coreName=TTF_OpenFont("menu.ttf",22);caption=TTF_OpenFont("menu.ttf",17);
 page=SDL_CreateRGBSurface(0,1280,1024,32,0xff0000,0xff00,0xff,0xff000000);
 if(!big||!small||!coreName||!caption||!page){cerr<<SDL_GetError();return 2;}
 if(mode=="--loading-preview"){loading();animate(nullptr,argc>3?clamp(atoi(argv[3]),0,1999)/100:0,-1);return SDL_SaveBMP(page,"loading.bmp")!=0;}
 bool enabled=access(demo::marker,F_OK)==0;
 auto pick=[&](){return demo::choose(games,last,SDL_GetPerformanceCounter()^getpid());};
 int automatic=enabled && mode=="--rotate" ? pick() : -1;
 // SDL sends current pedal and hat positions when opening the joystick.
 // Prime the baseline before watching for takeover on a direct rotation.
 if(automatic>=0){
  SDL_Event initial;
  while(SDL_PollEvent(&initial))activity(initial);
 }
 // The cabinet exposes shifter up/down as hat 0 left/right.
 int hat=SDL_HAT_CENTERED;
 if(stick){SDL_JoystickUpdate();hat=SDL_JoystickGetHat(stick,0);}
 bool dirty=true,go=false;int dir=0,shown=groups[current].index();Uint32 next=0,start=SDL_GetTicks(),idle=start;
 while(!go && automatic<0){
  if(dirty){draw(enabled);dirty=false;
   if(preview)return SDL_SaveBMP(page,"preview.bmp")!=0;
   if(test){step(1);step(-1);break;}
   if(SDL_UpdateTexture(tex,nullptr,page->pixels,page->pitch)<0||SDL_RenderCopy(renderer,tex,nullptr,nullptr)<0)return 2;
   SDL_RenderPresent(renderer);shown=groups[current].index();idle=SDL_GetTicks();
  }
  SDL_Event e;Uint32 now=SDL_GetTicks();
  while(!go&&SDL_PollEvent(&e)){
   if(e.type==SDL_QUIT)return 10;
   if(activity(e))idle=now;
   if((e.type==SDL_JOYBUTTONDOWN && e.jbutton.button==2 && now-start>300) ||
      (e.type==SDL_MOUSEBUTTONDOWN && now-start>300 &&
       e.button.x>=attractToggle.x && e.button.x<attractToggle.x+attractToggle.w &&
       e.button.y>=attractToggle.y && e.button.y<attractToggle.y+attractToggle.h) ||
      (e.type==SDL_KEYDOWN && !e.key.repeat && e.key.keysym.sym==SDLK_m)){
    if(demo::save(!enabled))enabled=!enabled;
    else statusText="Could not save attract mode setting";
    dirty=true;
    continue;
   }
   if(e.type==SDL_JOYHATMOTION && e.jhat.hat==0 && e.jhat.value!=hat){
    hat=e.jhat.value;
    if(hat==SDL_HAT_LEFT || hat==SDL_HAT_RIGHT){
     shiftCore(hat==SDL_HAT_LEFT?-1:1);dirty=true;next=now+400;
    }
   }
   if(e.type==SDL_JOYAXISMOTION&&e.jaxis.axis==0){int v=e.jaxis.value;int d=v>14500?1:v< -14500?-1:abs(v)<8500?0:dir;
    if(d!=dir){dir=d;if(dir){step(dir);dirty=true;next=now+400;}}}
   if(e.type==SDL_JOYAXISMOTION&&e.jaxis.axis==5&&e.jaxis.value>250&&now-start>450)go=true;
   if(e.type==SDL_JOYBUTTONDOWN&&now-start>300){
    const int b=e.jbutton.button;
    if(b==0||b==1||b==5||b==7)go=true;
   }
   if(e.type==SDL_KEYDOWN){int key=e.key.keysym.sym;if(key==SDLK_ESCAPE)return 10;if(key==SDLK_RETURN)go=true;
    if(!e.key.repeat&&(key==SDLK_UP||key==SDLK_DOWN)){shiftCore(key==SDLK_UP?-1:1);dirty=true;}
    if(key==SDLK_LEFT||key==SDLK_RIGHT){step(key==SDLK_LEFT?-1:1);dirty=true;}}
   if(e.type==SDL_MOUSEBUTTONDOWN&&now-start>300)go=true;
  }
  // Launch the visible game, never a pending wheel step or repeat.
  if(go)break;
  if(dir&&Sint32(now-next)>=0){step(dir);dirty=true;next=now+155;}
  if(!dirty && !dir && demo::due(enabled,now,idle)){automatic=pick();idle=now;}
  SDL_Delay(12);
 }
 auto& g=games[automatic>=0?automatic:shown];if(test){cout<<g.core<<'|'<<g.res<<'|'<<g.rom<<endl;return 0;}
 // Replace buffered menu frames; skip the hint for system entries.
 bool hint=!g.rom.empty();
 if(hint){loading();animate(nullptr,0,-1);hint=SDL_UpdateTexture(tex,nullptr,page->pixels,page->pitch)==0;}
 SDL_SetRenderDrawColor(renderer,0,0,0,255);
 for(int i=0;i<3;i++){
  if(!hint||SDL_RenderCopy(renderer,tex,nullptr,nullptr)<0)SDL_RenderClear(renderer);
  SDL_RenderPresent(renderer);
 }
 if(hint){
  Uint32 began=SDL_GetTicks();int last=0;
  for(;;){
   Uint32 elapsed=SDL_GetTicks()-began;
   if(elapsed>=2000)break;
   int frame=elapsed/100;
   if(frame==last){SDL_Delay(100-elapsed%100);continue;}
   if(!animate(tex,frame,last)||SDL_RenderCopy(renderer,tex,nullptr,nullptr)<0)break;
   SDL_RenderPresent(renderer);last=frame;
  }
 }
 // A player can take over even during the two-second launch hint.
 if(automatic>=0){
  SDL_Event e;
  while(SDL_PollEvent(&e)){
   if(e.type==SDL_KEYDOWN || e.type==SDL_KEYUP){
    auto key=e.key.keysym.sym;
    if(key==SDLK_VOLUMEUP || key==SDLK_VOLUMEDOWN || key==SDLK_MUTE || key==SDLK_AUDIOMUTE)continue;
   }
   if(activity(e))automatic=-1;
  }
 }
 ofstream("/run/openroad-last")<<(g.rom.empty()?g.core:g.rom)<<'\n';
 TTF_CloseFont(big);TTF_CloseFont(small);TTF_CloseFont(coreName);TTF_CloseFont(caption);TTF_Quit();SDL_FreeSurface(page);if(stick)SDL_JoystickClose(stick);
 SDL_DestroyTexture(tex);SDL_DestroyRenderer(renderer);SDL_DestroyWindow(window);SDL_Quit();
 if(g.core=="stock")return 10;
 // The existing frontend owns the game and can reap the demo watcher separately.
 // Catalog names exclude pipes and line breaks. Never interpret paths as shell code.
 ofstream request("/run/openroad-launch");
 request<<(automatic>=0?"demo":"play")<<'|'<<g.core<<'|'<<g.res<<'|'<<g.rom<<'\n';
 request.close();
 return request ? 11 : 2;
}
