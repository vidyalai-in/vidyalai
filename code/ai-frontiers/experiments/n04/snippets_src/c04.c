#include <ctype.h>
#include <stdio.h>
#include <string.h>

static int hexval(char c)
{
    if (c >= '0' && c <= '9')
        return c - '0';
    c = (char)tolower((unsigned char)c);
    if (c >= 'a' && c <= 'f')
        return c - 'a' + 10;
    return -1;
}

/* Decode a hex string such as "deadbeef" into a NUL-terminated key. */
int parse_key(const char *hex, char *out, size_t out_size)
{
    size_t i = 0;

    while (hex[0] && hex[1] && i < out_size) { /*@BUG*/
        int hi = hexval(hex[0]);
        int lo = hexval(hex[1]);
        if (hi < 0 || lo < 0)
            return -1;
        out[i++] = (char)((hi << 4) | lo);
        hex += 2;
    }
    out[i] = '\0'; /*@BUG*/
    return (int)i;
}

int main(int argc, char **argv)
{
    char key[16];

    if (argc != 2)
        return 1;
    if (parse_key(argv[1], key, sizeof(key)) < 0) {
        fprintf(stderr, "bad key\n");
        return 1;
    }
    printf("key has %zu bytes before the first zero\n", strlen(key));
    return 0;
}
