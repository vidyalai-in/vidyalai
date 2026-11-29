#include <stdlib.h>
#include <string.h>

struct strbuf {
    char *data;
    size_t len;
    size_t cap;
};

static int strbuf_grow(struct strbuf *sb, size_t extra)
{
    if (sb->len + extra + 1 <= sb->cap)
        return 0;
    size_t ncap = (sb->cap ? sb->cap * 2 : 64);
    while (ncap < sb->len + extra + 1)
        ncap *= 2;
    char *p = realloc(sb->data, ncap);
    if (!p)
        return -1;
    sb->data = p;
    sb->cap = ncap;
    return 0;
}

int strbuf_append(struct strbuf *sb, const char *s)
{
    size_t n = strlen(s);
    if (strbuf_grow(sb, n))
        return -1;
    memcpy(sb->data + sb->len, s, n + 1);
    sb->len += n;
    return 0;
}

/* Append a key=value line and upper-case the key in place. */
int strbuf_add_header(struct strbuf *sb, const char *key, const char *value)
{
    char *key_start = sb->data + sb->len; /*@BUG*/

    if (strbuf_append(sb, key) || strbuf_append(sb, "=") ||
        strbuf_append(sb, value) || strbuf_append(sb, "\n"))
        return -1;
    for (char *p = key_start; *p && *p != '='; p++) /*@BUG*/
        if (*p >= 'a' && *p <= 'z')
            *p -= 32;
    return 0;
}
