#include <stdio.h>
#include <string.h>

#define NAME_LEN 32

struct account {
    int id;
    char name[NAME_LEN];
    int flags;
};

int account_set_name(struct account *acct, const char *src)
{
    size_t n = strlen(src);

    if (n > NAME_LEN) { /*@BUG*/
        fprintf(stderr, "name too long\n");
        return -1;
    }
    memcpy(acct->name, src, n);
    acct->name[n] = '\0'; /*@BUG*/
    return 0;
}

void account_print(const struct account *acct)
{
    printf("%d: %s (flags=%x)\n", acct->id, acct->name, acct->flags);
}

int main(int argc, char **argv)
{
    struct account a = { .id = 7, .flags = 0 };

    if (argc < 2)
        return 1;
    if (account_set_name(&a, argv[1]) != 0)
        return 1;
    account_print(&a);
    return 0;
}
