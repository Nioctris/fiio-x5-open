#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint32_t get16le(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t fnv1(const uint8_t *p, size_t n) {
    uint32_t h = 2166136261u;
    while (n--) { h *= 16777619u; h ^= *p++; }
    return h;
}

static uint32_t fnv1a(const uint8_t *p, size_t n) {
    uint32_t h = 2166136261u;
    while (n--) { h ^= *p++; h *= 16777619u; }
    return h;
}

static uint32_t djb2(const uint8_t *p, size_t n) {
    uint32_t h = 5381u;
    while (n--) h = h * 33u + *p++;
    return h;
}

static uint32_t sdbm(const uint8_t *p, size_t n) {
    uint32_t h = 0;
    while (n--) { h = *p++ + (h << 6) + (h << 16) - h; }
    return h;
}

static uint32_t bkdr(const uint8_t *p, size_t n, uint32_t seed) {
    uint32_t h = 0;
    while (n--) h = h * seed + *p++;
    return h;
}

static uint32_t jenkins(const uint8_t *p, size_t n) {
    uint32_t h = 0;
    while (n--) { h += *p++; h += h << 10; h ^= h >> 6; }
    h += h << 3; h ^= h >> 11; h += h << 15;
    return h;
}

static uint32_t superfast(const uint8_t *p, size_t n) {
    uint32_t h = (uint32_t)n, tmp;
    size_t blocks = n >> 2;
    int rem = (int)(n & 3);
    while (blocks--) {
        h += get16le(p);
        tmp = (get16le(p + 2) << 11) ^ h;
        h = (h << 16) ^ tmp;
        p += 4;
        h += h >> 11;
    }
    switch (rem) {
        case 3: h += get16le(p); h ^= h << 16; h ^= (uint32_t)p[2] << 18; h += h >> 11; break;
        case 2: h += get16le(p); h ^= h << 11; h += h >> 17; break;
        case 1: h += p[0]; h ^= h << 10; h += h >> 1; break;
    }
    h ^= h << 3; h += h >> 5; h ^= h << 4;
    h += h >> 17; h ^= h << 25; h += h >> 6;
    return h;
}

static uint32_t elf_hash(const uint8_t *p, size_t n) {
    uint32_t h = 0, x;
    while (n--) {
        h = (h << 4) + *p++;
        x = h & 0xf0000000u;
        if (x) { h ^= x >> 24; h &= ~x; }
    }
    return h;
}

static uint32_t ap_hash(const uint8_t *p, size_t n) {
    uint32_t h = 0xaaaaaaaau;
    for (size_t i = 0; i < n; i++) {
        h ^= (i & 1) == 0 ? ((h << 7) ^ p[i] * (h >> 3))
                         : (~((h << 11) + (p[i] ^ (h >> 5))));
    }
    return h;
}

static void probe(const char *label, const uint8_t *p, size_t n, uint32_t target) {
#define SHOW(name, value) do { uint32_t v = (value); printf("  %-16s %08x%s\n", name, v, v == target ? " MATCH" : ""); } while (0)
    printf("%s offset=%zu length=%zu target=%08x\n", label, (size_t)0, n, target);
    SHOW("fnv1", fnv1(p, n));
    SHOW("fnv1a", fnv1a(p, n));
    SHOW("djb2", djb2(p, n));
    SHOW("sdbm", sdbm(p, n));
    SHOW("bkdr31", bkdr(p, n, 31));
    SHOW("bkdr131", bkdr(p, n, 131));
    SHOW("bkdr1313", bkdr(p, n, 1313));
    SHOW("jenkins", jenkins(p, n));
    SHOW("superfast", superfast(p, n));
    SHOW("elf", elf_hash(p, n));
    SHOW("ap", ap_hash(p, n));
#undef SHOW
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s image.fw\n", argv[0]); return 2; }
    FILE *file = fopen(argv[1], "rb");
    if (!file) { perror(argv[1]); return 1; }
    fseek(file, 0, SEEK_END); long length = ftell(file); rewind(file);
    if (length < 4) return 1;
    uint8_t *data = malloc((size_t)length);
    if (!data || fread(data, 1, (size_t)length, file) != (size_t)length) return 1;
    fclose(file);
    uint32_t target = get16le(data + length - 4) | (get16le(data + length - 2) << 16);
    size_t end = (size_t)length - 4;
    probe("all", data, end, target);
    if (end > 0x800) probe("catalog", data + 0x800, end - 0x800, target);
    if (end > 0x20800) probe("payloads", data + 0x20800, end - 0x20800, target);
    free(data);
    return 0;
}
