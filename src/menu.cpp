#include "catalog.hpp"
#include "demo.hpp"
#include <SDL2/SDL.h>
extern "C" {
 int TTF_Init(); void TTF_Quit(); void* TTF_OpenFont(const char*,int);void TTF_CloseFont(void*);
 SDL_Surface *TTF_RenderUTF8_Blended(void*,const char*,SDL_Color);
 SDL_Surface *IMG_Load(const char*);
}
static SDL_Surface* page;
static void* big;static void* small;
const unsigned ink=0x0a1321, white=0xf3f4ec, gold=0xffbb38,cyan=0x57e3ce;
void box(int x,int y,int w,int h,unsigned rgb){SDL_Rect r{x,y,w,h};SDL_FillRect(page,&r,0xff000000|rgb);}
void picture(SDL_Surface* src,int cx,int cy,int mw,int mh,int bright=255,bool shrink=false){
 if(!src)return;
 double scale=min(double(mw)/src->w,double(mh)/src->h);if(shrink)scale=min(scale,1.0);
 int w=max(1,int(scale*src->w)),h=max(1,int(scale*src->h));SDL_Rect r{cx-w/2,cy-h/2,w,h};
 SDL_SetSurfaceColorMod(src,bright,bright,bright);SDL_BlitScaled(src,nullptr,page,&r);SDL_FreeSurface(src);
}
void text(const string& s,int x,int y,int width,int height,unsigned color){
 SDL_Color c{Uint8(color>>16),Uint8(color>>8),Uint8(color),255};
 picture(TTF_RenderUTF8_Blended(height>32?big:small,s.c_str(),c),x,y,width,height,255,true);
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
static constexpr SDL_Rect attractToggle{500,956,280,48};
int pos=0;
void step(int delta){pos=(pos+int(games.size())+delta)%int(games.size());}
void draw(bool enabled){
 int n=games.size();auto &g=games[pos];
 box(0,0,1280,1024,ink);
 for(int y=0;y<760;y+=4){int v=min(y,760-y)/20;box(0,90+y,1280,4,0x0a1321+v*0x010202);}
 for(int i=0;i<10;i++)for(int j=0;j<2;j++)if((i+j)%2==0)box(52+i*14,40+j*14,14,14,white);
 text("SUPREME RUNOUT",340,54,245,31,white);text("/   GAME SELECT",586,54,196,28,cyan);
 char count[36];snprintf(count,sizeof count,"%02d   /   %02d",pos+1,n);text(count,1145,54,192,30,gold);
 box(52,96,1176,2,0x344456);
 for(int k:{-1,1,0}){
  auto& item=games[(pos+n+k)%n];int x=640+524*k,w=k?302:654,h=k?390:598;
  box(x-w/2-5,446-h/2-5,w+10,h+10,k?0x263b4c:gold);box(x-w/2,446-h/2,w,h,ink);
  auto img=item.art.empty()?nullptr:IMG_Load(item.art.c_str());
  if(img)picture(img,x,446,w-12,h-12,k?142:255);
  else{for(int i=-3;i<=3;i++)box(x+28*i-8,446-h/4,16,14,k?0x477387:cyan);
   text(item.title,x,446,w-32,64,k?0xb7c3cc:white);text(item.rom.empty()?"SYSTEM":item.core,x,446+h/4,w-32,28,gold);}
 }
 text(g.title,640,824,1156,76,white);
 text(statusText.empty()?(g.rom.empty()?"SYSTEM":g.rom.substr(0,g.rom.find('/'))):statusText,640,890,1120,32,cyan);
 box(52,944,1176,2,0x344456);
 text("<   WHEEL   >   SELECT",215,980,326,28,white);
 box(attractToggle.x,attractToggle.y,attractToggle.w,attractToggle.h,0x233345);
 disc(537,980,13,0xffd42b);
 text("ATTRACT",621,980,120,28,white);
 box(693,964,2,32,0x506678);
 text(enabled?"ON":"OFF",735,980,70,28,enabled?cyan:white);
 text("START      /      OPEN",1066,980,324,28,gold);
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
static constexpr int musicX=418,backX=640,nextX=862;
static void notes(int x,int y){
 for(int i=0;i<34;i++)box(x+i,y-i*12/34,1,12,white);
 box(x,y,6,35,white);box(x+28,y-10,6,36,white);
 disc(x-3,y+35,9,white);disc(x+25,y+25,9,white);
}
static void arrows(int x,bool forward){
 for(int offset:{-23,23})for(int i=0;i<42;i++){
  int h=25*i/41;
  box(x+offset+(forward?20-i:i-20),398-h,1,2*h+1,forward?0x818895:white);
 }
}
static void button(int x,bool down){
 bool music=x==musicX,dim=x==nextX;
 unsigned rim=music?0xffc009:dim?0x9b512a:0xff7614;
 unsigned dark=music?0xa56803:dim?0x532a1c:0xab3a06;
 unsigned light=music?0xffec79:dim?0xbd7445:0xffb64c;
 unsigned face=music?0xffda56:dim?0x925938:0xff9b43;
 int y=down?559:550;
 box(x-102,450,204,204,panel);
 disc(x,560,87,0x0c1016);
 if(down){disc(x,552,99,dark);disc(x,552,94,light);}
 disc(x,552,86,dark);disc(x,550,83,rim);disc(x,548,79,light);
 disc(x,550,76,rim);disc(x,553,68,dark);disc(x,555,65,light);
 disc(x,552,62,dark);disc(x,y,55,face);
 disc(x,y+2,52,down?(music?0xfff6bd:0xffd9a0):face);
 disc(x-47,504,5,light);disc(x-39,497,3,light);
}
// Update the existing texture in place. No frame list or animation thread.
static bool updateArea(SDL_Texture* tex,SDL_Rect r){
 if(!tex)return true; // software preview
 auto pixels=static_cast<Uint8*>(page->pixels)+r.y*page->pitch+4*r.x;
 return SDL_UpdateTexture(tex,&r,pixels,page->pitch)==0;
}
static int presses(int frame){
 bool hold=frame>=3&&frame<17;
 bool tap=(frame>=6&&frame<9)||(frame>=12&&frame<15);
 return (hold?1:0)|(tap?2:0);
}
static bool animate(SDL_Texture* tex,int frame,int last){
 for(int i=0;i<10;i++){
  int age=(frame+10-i)%10;
  box(443+40*i,242,34,9,age==0?white:age==1?cyan:age==2?0x328e87:0x263b4c);
 }
 if(!updateArea(tex,{443,242,394,9}))return false;
 int state=presses(frame),changed=last<0?3:state^presses(last);
 if(changed&1){button(musicX,state&1);if(!updateArea(tex,{musicX-102,450,204,204}))return false;}
 if(changed&2){button(backX,state&2);if(!updateArea(tex,{backX-102,450,204,204}))return false;}
 return true;
}
static void loading(){
 box(0,0,1280,1024,ink);
 for(int x:{262,918})for(int i=0;i<5;i++)for(int j=0;j<2;j++)
  if((i+j)%2==0)box(x+20*i,158+20*j,20,20,white);
 text("LOADING",640,178,510,88,white);
 box(148,294,365,3,0x344456);box(767,294,365,3,0x344456);
 text("TO EXIT",640,295,210,32,cyan);
 for(int x:{musicX-86,nextX+86})for(int y:{374,642})disc(x,y,28,panel);
 box(musicX-86,346,616,324,panel);box(musicX-114,374,672,268,panel);
 notes(musicX-36,377);notes(musicX+6,397);
 arrows(backX,false);arrows(nextX,true);button(nextX,false);
 text("HOLD",musicX,705,190,46,white);text("TAP TWICE",backX,705,202,46,white);
 text("YELLOW MUSIC",musicX,754,192,28,0xffd42b);
 text("LEFT ORANGE",backX,754,192,28,0xff8b38);
 box(148,822,984,2,0x344456);
 text("Keep yellow held for both taps.",640,884,980,32,white);
}
int main(int argc,char**argv){
 string mode=argc>1?argv[1]:"";string root=argc>2?argv[2]:"/mnt/roms";catalog(root);
 if(mode=="--list")return listing();
 string last;getline(ifstream("/run/openroad-last"),last);
 for(size_t i=0;i<games.size();i++)if((games[i].rom.empty()?games[i].core:games[i].rom)==last)pos=i;
 if(argc>3&&mode!="--loading-preview")step(atoi(argv[3]));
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
 page=SDL_CreateRGBSurface(0,1280,1024,32,0xff0000,0xff00,0xff,0xff000000);
 if(!big||!small||!page){cerr<<SDL_GetError();return 2;}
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
 bool dirty=true,go=false;int dir=0,shown=pos;Uint32 next=0,start=SDL_GetTicks(),idle=start;
 while(!go && automatic<0){
  if(dirty){draw(enabled);dirty=false;
   if(preview)return SDL_SaveBMP(page,"preview.bmp")!=0;
   if(test){step(1);step(-1);break;}
   if(SDL_UpdateTexture(tex,nullptr,page->pixels,page->pitch)<0||SDL_RenderCopy(renderer,tex,nullptr,nullptr)<0)return 2;
   SDL_RenderPresent(renderer);shown=pos;idle=SDL_GetTicks();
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
   if(e.type==SDL_JOYAXISMOTION&&e.jaxis.axis==0){int v=e.jaxis.value;int d=v>14500?1:v< -14500?-1:abs(v)<8500?0:dir;
    if(d!=dir){dir=d;if(dir){step(dir);dirty=true;next=now+400;}}}
   if(e.type==SDL_JOYAXISMOTION&&e.jaxis.axis==5&&e.jaxis.value>250&&now-start>450)go=true;
   if(e.type==SDL_JOYBUTTONDOWN&&now-start>300){
    const int b=e.jbutton.button;
    if(b==0||b==1||b==5||b==7)go=true;
   }
   if(e.type==SDL_KEYDOWN){int key=e.key.keysym.sym;if(key==SDLK_ESCAPE)return 10;if(key==SDLK_RETURN)go=true;
    if(key==SDLK_LEFT||key==SDLK_RIGHT){step(key==SDLK_LEFT?-1:1);dirty=true;}}
   if(e.type==SDL_MOUSEBUTTONDOWN&&now-start>300)go=true;
  }
  // Launch the visible game, never a pending wheel step or repeat.
  if(go){pos=shown;break;}
  if(dir&&Sint32(now-next)>=0){step(dir);dirty=true;next=now+155;}
  if(!dirty && !dir && demo::due(enabled,now,idle)){automatic=pick();idle=now;}
  SDL_Delay(12);
 }
 if(automatic>=0)pos=automatic;
 auto& g=games[pos];if(test){cout<<g.core<<'|'<<g.res<<'|'<<g.rom<<endl;return 0;}
 // Replace buffered carousel frames; skip the hint for system entries.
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
 TTF_CloseFont(big);TTF_CloseFont(small);TTF_Quit();SDL_FreeSurface(page);if(stick)SDL_JoystickClose(stick);
 SDL_DestroyTexture(tex);SDL_DestroyRenderer(renderer);SDL_DestroyWindow(window);SDL_Quit();
 if(g.core=="stock")return 10;
 // The existing frontend owns the game and can reap the demo watcher separately.
 // Catalog names exclude pipes and line breaks. Never interpret paths as shell code.
 ofstream request("/run/openroad-launch");
 request<<(automatic>=0?"demo":"play")<<'|'<<g.core<<'|'<<g.res<<'|'<<g.rom<<'\n';
 request.close();
 return request ? 11 : 2;
}
