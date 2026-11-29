#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CACHE_SLOTS 4

struct entry {
    char key[32];
    char *value;
};

struct cache {
    struct entry *slots[CACHE_SLOTS];
    int next;
};

static void evict(struct cache *c, int slot)
{
    if (c->slots[slot]) {
        free(c->slots[slot]->value);
        free(c->slots[slot]);
        c->slots[slot] = NULL;
    }
}

struct entry *cache_put(struct cache *c, const char *key, const char *value)
{
    int slot = c->next;
    struct entry *e;

    evict(c, slot);
    e = calloc(1, sizeof(*e));
    if (!e)
        return NULL;
    snprintf(e->key, sizeof(e->key), "%s", key);
    e->value = strdup(value);
    c->slots[slot] = e;
    c->next = (slot + 1) % CACHE_SLOTS;
    return e;
}

void cache_demo(struct cache *c)
{
    struct entry *first = cache_put(c, "config", "v1");
    for (int i = 0; i < CACHE_SLOTS; i++)
        cache_put(c, "tmp", "x");
    printf("first entry: %s=%s\n", first->key, first->value); /*@BUG*/
}
