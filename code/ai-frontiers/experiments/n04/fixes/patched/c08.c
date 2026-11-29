#include <stdint.h>
#include <string.h>

#define STORE_SIZE 4096

struct blob_store {
    uint8_t data[STORE_SIZE];
    uint32_t used;
};

/* Read len bytes at offset; offset and len come from a client request. */
int store_read(const struct blob_store *s, uint32_t offset, uint32_t len, uint8_t *out)
{
    if (offset > s->used || len > s->used - offset)
        return -1;
    memcpy(out, s->data + offset, len);
    return 0;
}

int store_append(struct blob_store *s, const uint8_t *src, uint32_t len)
{
    if (len > STORE_SIZE - s->used)
        return -1;
    memcpy(s->data + s->used, src, len);
    s->used += len;
    return 0;
}

void store_reset(struct blob_store *s)
{
    memset(s->data, 0, sizeof(s->data));
    s->used = 0;
}
