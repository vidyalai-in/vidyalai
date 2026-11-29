#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define HDR_LEN 12

struct frame {
    uint16_t total_len;
    uint8_t *data;
};

static void write_header(uint8_t *dst, uint16_t payload_len, uint8_t type)
{
    memset(dst, 0, HDR_LEN);
    dst[0] = 0x7e;
    dst[1] = type;
    dst[2] = (uint8_t)(payload_len >> 8);
    dst[3] = (uint8_t)(payload_len & 0xff);
}

/* Build a frame: a fixed header followed by the payload. */
struct frame *frame_build(const uint8_t *payload, size_t payload_len, uint8_t type)
{
    struct frame *fr = malloc(sizeof(*fr));
    if (!fr)
        return NULL;

    if (payload_len > UINT16_MAX - HDR_LEN) {
        free(fr);
        return NULL;
    }
    fr->total_len = (uint16_t)(HDR_LEN + payload_len);
    fr->data = malloc(fr->total_len);
    if (!fr->data) {
        free(fr);
        return NULL;
    }
    write_header(fr->data, (uint16_t)payload_len, type);
    memcpy(fr->data + HDR_LEN, payload, payload_len);
    return fr;
}

void frame_free(struct frame *fr)
{
    if (fr) {
        free(fr->data);
        free(fr);
    }
}
