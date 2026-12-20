#pragma once
#include <stdint.h>

// Compact image geometry, in 512-byte sectors unless marked otherwise.
enum { SECTOR = 512, MIB = 1048576, SYSTEM_SECTORS = 512*2048, START = 4096+SYSTEM_SECTORS,
       INITIAL = 1026*2048, RESERVED = 32, FAT = 524288, DATA = RESERVED + 2*FAT, CLUSTER = 16 };

const char *expand(int disk, int part, uint64_t bytes, const unsigned char *pending,
                   void (*progress)(int), uint32_t *size);
