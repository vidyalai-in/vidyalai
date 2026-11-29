#include <stdint.h>
#include <string.h>

#define RING_SIZE 64

struct ring {
    uint8_t buf[RING_SIZE];
    size_t head;
    size_t len;
};

size_t ring_write(struct ring *r, const uint8_t *src, size_t n)
{
    size_t written = 0;

    while (written < n && r->len < RING_SIZE) {
        r->buf[(r->head + r->len) % RING_SIZE] = src[written];
        r->len++;
        written++;
    }
    return written;
}

size_t ring_read(struct ring *r, uint8_t *dst, size_t n)
{
    size_t got = 0;

    while (got < n && r->len > 0) {
        dst[got++] = r->buf[r->head];
        r->head = (r->head + 1) % RING_SIZE;
        r->len--;
    }
    return got;
}

void ring_init(struct ring *r)
{
    memset(r, 0, sizeof(*r));
}
