#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct point {
    int32_t x;
    int32_t y;
    int32_t z;
};

struct point_set {
    size_t count;
    struct point *pts;
};

/* Load points from a buffer: an 8-byte count followed by packed points. */
struct point_set *points_load(const uint8_t *buf, size_t len)
{
    struct point_set *ps;
    uint64_t count;

    if (len < 8)
        return NULL;
    memcpy(&count, buf, 8);
    if (count > (len - 8) / sizeof(struct point))
        return NULL;

    ps = malloc(sizeof(*ps));
    if (!ps)
        return NULL;
    ps->pts = calloc(count ? (size_t)count : 1, sizeof(struct point));
    if (!ps->pts) {
        free(ps);
        return NULL;
    }
    ps->count = (size_t)count;
    memcpy(ps->pts, buf + 8, ps->count * sizeof(struct point));
    return ps;
}

void points_free(struct point_set *ps)
{
    if (ps) {
        free(ps->pts);
        free(ps);
    }
}
