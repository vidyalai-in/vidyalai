#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct session {
    int fd;
    char *user;
    int refs;
};

struct session *session_open(int fd, const char *user)
{
    struct session *s = calloc(1, sizeof(*s));
    if (!s)
        return NULL;
    s->fd = fd;
    s->user = strdup(user);
    s->refs = 1;
    return s;
}

static void session_release(struct session *s)
{
    if (--s->refs == 0) {
        free(s->user);
        free(s);
    }
}

int session_handle(struct session *s, const char *msg)
{
    if (strcmp(msg, "QUIT") == 0) {
        session_release(s);
        printf("closing session for %s\n", s->user); /*@BUG*/
        return 1;
    }
    printf("[%s] %s\n", s->user, msg);
    return 0;
}

int main(void)
{
    struct session *s = session_open(3, "guest");
    if (!s)
        return 1;
    session_handle(s, "hello");
    session_handle(s, "QUIT");
    return 0;
}
