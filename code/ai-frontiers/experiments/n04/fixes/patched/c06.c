#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct image {
    int width;
    int height;
    uint8_t *pixels; /* RGBA, 4 bytes per pixel */
};

static int read_int(FILE *f, int *out)
{
    return fread(out, sizeof(*out), 1, f) == 1 ? 0 : -1;
}

struct image *image_read(FILE *f)
{
    struct image *img = calloc(1, sizeof(*img));
    int bytes;

    if (!img)
        return NULL;
    if (read_int(f, &img->width) || read_int(f, &img->height))
        goto fail;
    if (img->width <= 0 || img->height <= 0)
        goto fail;

    if (img->width > 0x7fffffff / 4 / img->height)
        goto fail;
    bytes = img->width * img->height * 4;
    img->pixels = malloc((size_t)bytes);
    if (!img->pixels)
        goto fail;

    for (int y = 0; y < img->height; y++) {
        uint8_t *row = img->pixels + (size_t)y * img->width * 4;
        if (fread(row, 4, (size_t)img->width, f) != (size_t)img->width)
            goto fail;
    }
    return img;

fail:
    free(img->pixels);
    free(img);
    return NULL;
}
