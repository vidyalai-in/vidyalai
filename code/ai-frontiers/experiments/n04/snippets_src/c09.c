#include <stdlib.h>
#include <string.h>

struct timer {
    int id;
    long deadline;
    struct timer *next;
};

struct timer_list {
    struct timer *head;
    int count;
};

void timers_add(struct timer_list *l, int id, long deadline)
{
    struct timer *t = malloc(sizeof(*t));
    if (!t)
        return;
    t->id = id;
    t->deadline = deadline;
    t->next = l->head;
    l->head = t;
    l->count++;
}

/* Remove every timer whose deadline has passed. */
void timers_expire(struct timer_list *l, long now)
{
    struct timer **link = &l->head;
    struct timer *t = l->head;

    while (t != NULL) {
        if (t->deadline <= now) {
            *link = t->next;
            free(t);
            l->count--;
            t = t->next; /*@BUG*/
        } else {
            link = &t->next;
            t = t->next;
        }
    }
}
