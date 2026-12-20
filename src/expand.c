// Compact image only. The FATs and all file data stay at fixed offsets.
// A larger MBR partition with the old filesystem is safe to retry. Publish
// the larger primary boot sector last, after its backup and free count.
#define _FILE_OFFSET_BITS 64
#include "expand.h"
#include <string.h>
#include <unistd.h>

enum { LENGTH = 446+12, TOTAL = 32 };

static uint32_t le(const unsigned char *p) {
    return p[0] | p[1]<<8 | p[2]<<16 | (uint32_t)p[3]<<24;
}

static void store(unsigned char *p, uint32_t n) {
    for (int i=0; i<4; i++) p[i] = n >> (8*i);
}

static int sector(int fd, off_t at, unsigned char *buf) {
    return pread(fd, buf, SECTOR, at) == SECTOR;
}

static int update(int fd, off_t at, const unsigned char *data) {
    unsigned char check[SECTOR];
    return pwrite(fd, data, SECTOR, at) == SECTOR && fsync(fd) == 0 &&
           sector(fd, at, check) && !memcmp(data, check, SECTOR);
}

static int matches(const unsigned char *actual, const unsigned char *original,
                   int field, uint32_t target) {
    return !memcmp(actual, original, field) &&
           !memcmp(actual+field+4, original+field+4, SECTOR-field-4) &&
           (le(actual+field)==le(original+field) || le(actual+field)==target);
}

static int valid_info(const unsigned char *p) {
    return le(p)==0x41615252 && le(p+484)==0x61417272 && le(p+508)==0xaa550000;
}

// On the cabinet use the exclusively opened partition for FAT I/O. In
// regular-file tests both descriptors point at the same sparse image.
const char *expand(int disk, int part, uint64_t bytes, const unsigned char *pending,
                   void (*progress)(int), uint32_t *size) {
    const unsigned char *boot = pending + 2*SECTOR;
    const off_t base = part==disk ? (off_t)START*SECTOR : 0;
    unsigned char mbr[SECTOR], ebr[SECTOR], primary[SECTOR], backup[SECTOR];
    unsigned char info[SECTOR], other[SECTOR], empty[SECTOR] = {0};
    if (bytes % SECTOR || bytes/SECTOR < START+INITIAL || bytes > (512ULL<<30))
        return "Use a card from 2 GB to 512 GB.";
    uint32_t target = bytes/SECTOR - START;
    *size = target;
    if (!sector(disk, 0, mbr) || !sector(disk, MIB, ebr) ||
        !sector(part, base, primary) || !sector(part, base+6*SECTOR, backup) ||
        !sector(part, base+SECTOR, info) || !sector(part, base+7*SECTOR, other))
        return "Could not read the card.";

    if (memcmp(mbr+510,"\x55\xaa",2) || memcmp(ebr+510,"\x55\xaa",2) ||
        le(pending+LENGTH)!=INITIAL || le(pending+454)!=START ||
        pending[450]!=0x0c || pending[466]!=5 || le(pending+470)!=2048 ||
        le(pending+474)!=START-2048 || memcmp(pending+478, empty, 32) ||
        !matches(mbr, pending, LENGTH, target) || memcmp(ebr, pending+SECTOR, SECTOR) ||
        ebr[450]!=0x83 || le(ebr+454)!=2048 || le(ebr+458)!=START-4096 ||
        memcmp(ebr+462, empty, 48))
        return "The partition layout has changed.";

    if (memcmp(boot+510,"\x55\xaa",2) || le(boot+TOTAL)!=INITIAL ||
        le(boot+28)!=START || le(boot+36)!=FAT ||
        boot[11] || boot[12]!=2 || boot[13]!=CLUSTER || boot[14]!=RESERVED ||
        boot[15] || boot[16]!=2 || le(boot+48)!=0x00060001 ||
        !matches(primary, boot, TOTAL, target) || !matches(backup, boot, TOTAL, target) ||
        !valid_info(info) || (!valid_info(other) && memcmp(other, empty, SECTOR)) ||
        le(primary+TOTAL)>le(mbr+LENGTH) || le(backup+TOTAL)>le(mbr+LENGTH))
        return "GAMES does not match this image.";
    if (le(primary+TOTAL)==target) {
        if (le(backup+TOTAL)!=target) return "The FAT32 boot records disagree.";
        return NULL; // Power was lost after publishing, before clearing the marker.
    }

    // Check both copies, including the newly exposed entries. Never assume
    // that unused space was zeroed by the flasher. Count free clusters
    // directly instead of trusting a possibly stale Windows FSInfo hint.
    uint32_t old = (INITIAL-DATA)/CLUSTER + 2, end = (target-DATA)/CLUSTER + 2;
    if (end > FAT*(SECTOR/4)) return "This card exceeds the reserved FAT size.";
    uint32_t free_count = 0;
    static unsigned char a[128*1024], b[sizeof a];
    for (uint32_t pos=0; pos<end*4;) {
        uint32_t count = end*4-pos;
        if (count>sizeof a) count=sizeof a;
        off_t off = base + RESERVED*SECTOR + pos;
        if (pread(part,a,count,off)!=(ssize_t)count ||
            pread(part,b,count,off+FAT*SECTOR)!=(ssize_t)count ||
            memcmp(a,b,count)) return "Could not verify both FAT32 tables.";
        if (!pos && ((le(a)&0x0fffffff)!=0x0ffffff8 || (le(a+4)&0x0fffffff)!=0x0fffffff))
            return "Check GAMES and safely eject the card.";
        for (uint32_t i=0; i<count; i+=4) {
            uint32_t index=(pos+i)/4, entry=le(a+i)&0x0fffffff;
            if (index>=old && entry) return "The reserved FAT space is in use.";
            if (index>=2 && (entry==1 || (entry>=old && entry<0x0ffffff7)))
                return "Check GAMES for filesystem errors.";
            if (index>=2 && entry==0) ++free_count;
        }
        pos+=count;
        progress(5 + (uint64_t)pos*75/(end*4));
    }

    if (le(mbr+LENGTH)!=target) {
        store(mbr+LENGTH, target);
        if (!update(disk,0,mbr)) return "Could not verify the partition update.";
    }
    progress(85);
    store(backup+TOTAL, target);
    store(info+488, free_count);
    store(info+492, 0xffffffff);
    if (!update(part,base+6*SECTOR,backup) ||
        !update(part,base+7*SECTOR,info) || !update(part,base+SECTOR,info))
        return "Could not verify FAT32 metadata.";
    progress(95);
    if (!update(part,base,backup)) return "Could not verify GAMES.";
    return NULL;
}
