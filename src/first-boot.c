#define _FILE_OFFSET_BITS 64
#include <SDL2/SDL.h>
#include <fcntl.h>
#include <linux/blkpg.h>
#include <linux/fs.h>
#include "expand.h"
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

extern int TTF_Init(void);
extern void *TTF_OpenFont(const char *, int);
extern SDL_Surface *TTF_RenderUTF8_Blended(void *, const char *, SDL_Color);

static SDL_Surface *page;
static SDL_Renderer *renderer;
static SDL_Texture *texture;
static void *large, *small;
static char capacity_text[96];
static const unsigned ink=0x080e1c, white=0xfff7e6, gold=0xffc251, cyan=0x54eed9;

static void box(int x, int y, int w, int h, unsigned color) {
    SDL_Rect r={x,y,w,h};
    SDL_FillRect(page,&r,0xff000000|color);
}

static void text(void *font, const char *s, int y, unsigned color) {
    SDL_Color c={color>>16,color>>8,color,255};
    SDL_Surface *line=TTF_RenderUTF8_Blended(font,s,c);
    if (!line) return;
    SDL_Rect dst={(1280-line->w)/2,y,0,0};
    SDL_BlitSurface(line,NULL,page,&dst);
    SDL_FreeSurface(line);
}

static int screen(int percent, const char *error, int restart) {
    int done=percent==100;
    box(0,0,1280,1024,ink);
    unsigned colors[]={0xff553d,0xff8c30,gold};
    for (int j=0;j<3;j++) for (int i=0;i<46;i++) {
        int x=560+j*54+(46-i)/2;
        box(x,85+i,41,1,colors[j]);
    }
    text(small,"SUPREME RUNOUT",159,white);
    box(110,246,1060,598,0x101b30);
    box(110,246,1060,5,error ? 0xff553d : done ? cyan : gold);
    text(large,error ? "SETUP PAUSED" : done ? "SD CARD READY" : "FIRST TIME SETUP",297,white);
    const char *stage=percent<85 ? "Expanding GAMES to use the rest of your SD card" :
                                   "Verifying the expanded GAMES drive";
    text(small,error ? error : done ? capacity_text : stage,420,cyan);
    box(198,533,884,32,0x304057);
    if (!error) {
        char label[16];
        snprintf(label,sizeof label,"%d%%",percent);
        box(198,533,884*percent/100,32,done ? cyan : gold);
        for (int i=1;i<20;i++) box(198+i*884/20,533,4,32,0x101b30);
        text(small,label,580,white);
    }
    if (error) {
        box(198,533,884,32,0x101b30);
        text(small,"Power off and check the card on your computer.",590,gold);
        text(small,"Back up your files before making repairs.",759,white);
    } else if (done) {
        text(small,restart ? "Power off, then turn the cabinet on again." :
             "The game selector will open shortly.",700,white);
        text(small,"To add games, power off and move the card to your PC.",759,cyan);
    } else {
        text(small,"Keep the cabinet on and the card inserted.",700,gold);
        text(small,"Your existing games stay in place.",759,white);
    }
    for (int i=0;i<27;i++) for (int j=0;j<2;j++)
        if ((i+j)%2==0) box(438+15*i,923+15*j,15,15,0x41526b);
    if (!renderer) return 1;
    SDL_PumpEvents();
    if (SDL_UpdateTexture(texture,NULL,page->pixels,page->pitch) ||
        SDL_RenderCopy(renderer,texture,NULL,NULL)) return 0;
    SDL_RenderPresent(renderer);
    return 1;
}

static void progress(int percent) {
    static int last=-1;
    if (renderer && percent!=last) screen(percent,NULL,0);
    last=percent;
}

static int display(int preview) {
    if (!preview) {
        if (SDL_Init(SDL_INIT_VIDEO)) return 0;
        SDL_ShowCursor(SDL_DISABLE);
        SDL_Window *window=SDL_CreateWindow("Supreme Runout",0,0,1280,1024,SDL_WINDOW_FULLSCREEN_DESKTOP);
        if (!window || !(renderer=SDL_CreateRenderer(window,-1,0))) return 0;
        texture=SDL_CreateTexture(renderer,SDL_PIXELFORMAT_ARGB8888,SDL_TEXTUREACCESS_STREAMING,1280,1024);
        if (!texture) return 0;
    }
    if (TTF_Init()) return 0;
    const char *font=preview ? "menu.ttf" : "/mnt/sdl/menu.ttf";
    large=TTF_OpenFont(font,72);
    small=TTF_OpenFont(font,34);
    page=SDL_CreateRGBSurface(0,1280,1024,32,0xff0000,0xff00,0xff,0xff000000);
    return large && small && page && screen(0,NULL,0);
}

static int read_marker(const char *name, unsigned char *record) {
    int fd=open(name,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
    struct stat st;
    int ok=fd>=0 && !fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size==1536 &&
           read(fd,record,1536)==1536;
    if (fd>=0) close(fd);
    return ok;
}

static int device(int fd, int number) {
    struct stat st;
    return fd>=0 && !fstat(fd,&st) && S_ISBLK(st.st_mode) && st.st_rdev==makedev(179,number);
}

static unsigned long start_sector(const char *path) {
    FILE *f=fopen(path,"r");
    unsigned long n=0;
    if (f) {
        if (fscanf(f,"%lu",&n)!=1) n=0;
        fclose(f);
    }
    return n;
}

static void show_capacity(uint32_t sectors) {
    // The usable data area excludes both FATs, reserved sectors and slack.
    uint64_t bytes=(uint64_t)((sectors-DATA)/CLUSTER)*CLUSTER*SECTOR;
    snprintf(capacity_text,sizeof capacity_text,"GAMES now has %.1f GB of total space.",bytes/1e9);
}

static const char *cabinet(int *restart) {
    const char *pending="/mnt/expand.pending";
    unsigned char record[1536];
    struct stat st;
    if (stat("/mnt",&st) || st.st_dev!=makedev(179,5) ||
        start_sector("/sys/class/block/mmcblk0p5/start")!=4096 ||
        start_sector("/sys/class/block/mmcblk0p5/size")!=SYSTEM_SECTORS ||
        start_sector("/sys/class/block/mmcblk0p1/start")!=START ||
        !read_marker(pending,record))
        return "Cannot identify the startup card.";
    int disk=open("/dev/mmcblk0",O_RDWR|O_NOFOLLOW);
    int part=open("/dev/mmcblk0p1",O_RDWR|O_EXCL|O_NOFOLLOW);
    int sector_size;
    uint64_t capacity, current;
    if (!device(disk,0) || !device(part,1) || ioctl(disk,BLKSSZGET,&sector_size) ||
        sector_size!=512 || ioctl(disk,BLKGETSIZE64,&capacity) ||
        ioctl(part,BLKGETSIZE64,&current) ||
        (current!=INITIAL*SECTOR && current+START*SECTOR!=capacity)) {
        if (part>=0) close(part);
        if (disk>=0) close(disk);
        return "GAMES is busy or the card layout differs.";
    }
    uint32_t sectors;
    const char *error=expand(disk,part,capacity,record,progress,&sectors);
    close(part);
    if (error) { close(disk); return error; }
    show_capacity(sectors);
    if (current!=sectors*512ULL) {
        // Refresh only p1. A whole-disk reread would race the mounted SYSTEM.
        struct blkpg_partition p={.start=START*SECTOR,.length=sectors*512LL,.pno=1};
        struct blkpg_ioctl_arg arg={BLKPG_RESIZE_PARTITION,0,sizeof p,&p};
        if (ioctl(disk,BLKPG,&arg) ||
            start_sector("/sys/class/block/mmcblk0p1/size")!=sectors) *restart=1;
    }
    close(disk);
    if (unlink(pending)) return "Cannot finish setup on SYSTEM.";
    sync();
    return NULL;
}

int main(int argc, char **argv) {
    // The simulation accepts regular files only. It never touches /dev or
    // removes the marker. It uses the same ARM code as the cabinet.
    if (argc==4 && !strcmp(argv[1],"--simulate")) {
        struct stat st;
        unsigned char record[1536];
        uint32_t sectors;
        if (!read_marker(argv[3],record) || lstat(argv[2],&st) || !S_ISREG(st.st_mode)) return 2;
        int fd=open(argv[2],O_RDWR|O_NOFOLLOW);
        if (fd<0 || fstat(fd,&st) || !S_ISREG(st.st_mode)) return 2;
        const char *error=expand(fd,fd,st.st_size,record,progress,&sectors);
        close(fd);
        if (error) fprintf(stderr,"%s\n",error);
        return error!=NULL;
    }
    if (argc==2 && !strcmp(argv[1],"--preview")) {
        if (!display(1)) return 1;
        screen(42,NULL,0);
        if (SDL_SaveBMP(page,"setup.bmp")) return 1;
        show_capacity(32000000000ULL/512-START);
        screen(100,NULL,0);
        if (SDL_SaveBMP(page,"ready.bmp")) return 1;
        screen(0,"The partition layout has changed.",0);
        return SDL_SaveBMP(page,"paused.bmp")!=0;
    }
    if (argc!=2 || strcmp(argv[1],"--cabinet") || !display(0)) return 1;
    SDL_Delay(2200);
    int restart=0;
    const char *error=cabinet(&restart);
    if (error) {
        fprintf(stderr,"Setup: %s\n",error);
        sync();
    }
    screen(error ? 0 : 100,error,restart);
    if (error || restart) for (;;) SDL_Delay(1000);
    SDL_Delay(4500);
    SDL_Quit();
    return 0;
}
