#include "catalog.hpp"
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
int pos=0;
void step(int delta){pos=(pos+int(games.size())+delta)%int(games.size());}
void draw(){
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
 box(52,944,1176,2,0x344456);text("<    WHEEL    >      SELECT",252,980,416,28,white);text("START      /      OPEN",1066,980,336,28,gold);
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
static void button(int x,unsigned face,unsigned rim,unsigned highlight){
 disc(x,537,112,0x060c15);disc(x,522,112,0x43566b);disc(x,522,108,0x101824);
 disc(x,522,98,rim);disc(x,518,93,highlight);disc(x,522,92,rim);
 disc(x,522,81,0x402319);disc(x,518,77,highlight);disc(x,522,76,face);
}
static void loading(){
 box(0,0,1280,1024,ink);
 for(int x:{262,918})for(int i=0;i<5;i++)for(int j=0;j<2;j++)
  if((i+j)%2==0)box(x+20*i,158+20*j,20,20,white);
 text("LOADING",640,178,510,88,white);
 box(148,325,365,3,0x344456);box(767,325,365,3,0x344456);
 text("TO EXIT",640,326,210,32,cyan);
 button(384,0xffd42b,0xc88308,0xfff4a1);
 box(379,478,12,72,ink);box(379,478,40,15,ink);disc(369,548,22,ink);
 box(610,516,60,12,white);box(634,492,12,60,white);
 button(896,0xff761c,0xc13b09,0xffbc74);
 text("2x",896,518,112,70,ink);
 text("HOLD",384,710,430,70,white);text("TAP TWICE",896,710,456,70,white);
 text("YELLOW MUSIC",384,782,440,32,0xffd42b);
 text("LEFT ORANGE",896,782,440,32,0xff8b38);
 box(148,851,984,2,0x344456);
 text("Keep yellow held for both taps.",640,908,980,32,white);
}
int main(int argc,char**argv){
 string mode=argc>1?argv[1]:"";string root=argc>2?argv[2]:"/mnt/roms";catalog(root);
 if(mode=="--list")return listing();
 string last;getline(ifstream("/run/openroad-last"),last);
 for(size_t i=0;i<games.size();i++)if((games[i].rom.empty()?games[i].core:games[i].rom)==last)pos=i;
 if(argc>3)step(atoi(argv[3]));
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
 if(mode=="--loading-preview"){loading();return SDL_SaveBMP(page,"loading.bmp")!=0;}
 bool dirty=true,go=false;int dir=0,shown=pos;Uint32 next=0,start=SDL_GetTicks();
 while(!go){
  if(dirty){draw();dirty=false;
   if(preview)return SDL_SaveBMP(page,"preview.bmp")!=0;
   if(test){step(1);step(-1);break;}
   if(SDL_UpdateTexture(tex,nullptr,page->pixels,page->pitch)<0||SDL_RenderCopy(renderer,tex,nullptr,nullptr)<0)return 2;
   SDL_RenderPresent(renderer);shown=pos;
  }
  SDL_Event e;Uint32 now=SDL_GetTicks();
  while(!go&&SDL_PollEvent(&e)){
   if(e.type==SDL_QUIT)return 10;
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
  if(dir&&Sint32(now-next)>=0){step(dir);dirty=true;next=now+155;}SDL_Delay(12);
 }
 auto& g=games[pos];if(test){cout<<g.core<<'|'<<g.res<<'|'<<g.rom<<endl;return 0;}
 // Replace buffered carousel frames; skip the hint for system entries.
 bool hint=!g.rom.empty();
 if(hint){loading();hint=SDL_UpdateTexture(tex,nullptr,page->pixels,page->pitch)==0;}
 SDL_SetRenderDrawColor(renderer,0,0,0,255);
 for(int i=0;i<3;i++){
  if(!hint||SDL_RenderCopy(renderer,tex,nullptr,nullptr)<0)SDL_RenderClear(renderer);
  SDL_RenderPresent(renderer);
 }
 if(hint)SDL_Delay(2000);
 ofstream("/run/openroad-last")<<(g.rom.empty()?g.core:g.rom)<<'\n';
 TTF_CloseFont(big);TTF_CloseFont(small);TTF_Quit();SDL_FreeSurface(page);if(stick)SDL_JoystickClose(stick);
 SDL_DestroyTexture(tex);SDL_DestroyRenderer(renderer);SDL_DestroyWindow(window);SDL_Quit();
 if(g.core=="stock")return 10;
 execl("/bin/sh","sh","./run.sh",g.core.c_str(),g.res.c_str(),g.rom.c_str(),(char*)nullptr);return 2;
}
