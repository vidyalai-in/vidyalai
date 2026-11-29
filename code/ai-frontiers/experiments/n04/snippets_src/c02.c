#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct sample_window {
    size_t count;
    int16_t *values;
};

struct sample_window *window_new(size_t count)
{
    struct sample_window *w = malloc(sizeof(*w));
    if (!w)
        return NULL;
    w->values = calloc(count, sizeof(int16_t));
    if (!w->values) {
        free(w);
        return NULL;
    }
    w->count = count;
    return w;
}

/* Copy the most recent samples from a capture buffer into the window. */
void window_fill(struct sample_window *w, const int16_t *capture, size_t avail)
{
    size_t n = avail < w->count ? avail : w->count;
    size_t start = avail - n;
    size_t i;

    for (i = 0; i <= n; i++) /*@BUG*/
        w->values[i] = capture[start + i];
}

long window_sum(const struct sample_window *w)
{
    long total = 0;
    for (size_t i = 0; i < w->count; i++)
        total += w->values[i];
    return total;
}

void window_free(struct sample_window *w)
{
    if (w) {
        free(w->values);
        free(w);
    }
}
