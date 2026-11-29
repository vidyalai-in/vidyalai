#include <stdio.h>
#include <string.h>

#define LABEL_LEN 32

struct device {
    int id;
    char label[LABEL_LEN];
};

int device_set_label(struct device *d, const char *src)
{
    size_t n = strlen(src);

    if (n >= sizeof(d->label)) {
        fprintf(stderr, "label too long\n");
        return -1;
    }
    memcpy(d->label, src, n);
    d->label[n] = '\0';
    return 0;
}

void device_print(const struct device *d)
{
    printf("device %d: %s\n", d->id, d->label);
}

int main(int argc, char **argv)
{
    struct device d = { .id = 1 };

    if (argc < 2)
        return 1;
    if (device_set_label(&d, argv[1]) != 0)
        return 1;
    device_print(&d);
    return 0;
}
