#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct record {
    uint32_t key;
    uint32_t value;
    char tag[24];
};

struct table {
    uint32_t count;
    struct record *rows;
};

/* Load a table from a buffer: a 4-byte row count followed by the rows. */
struct table *table_load(const uint8_t *buf, size_t len)
{
    struct table *t;
    uint32_t count;
    size_t bytes;

    if (len < 4)
        return NULL;
    memcpy(&count, buf, 4);
    if (count > (len - 4) / sizeof(struct record))
        return NULL;
    bytes = (size_t)count * sizeof(struct record);
    if (len - 4 < bytes)
        return NULL;

    t = malloc(sizeof(*t));
    if (!t)
        return NULL;
    t->rows = malloc(bytes);
    if (!t->rows) {
        free(t);
        return NULL;
    }
    t->count = count;
    for (uint32_t i = 0; i < count; i++)
        memcpy(&t->rows[i], buf + 4 + (size_t)i * sizeof(struct record), sizeof(struct record));
    return t;
}

void table_free(struct table *t)
{
    if (t) {
        free(t->rows);
        free(t);
    }
}
