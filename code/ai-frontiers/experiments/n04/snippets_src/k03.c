#include <stdlib.h>

struct job {
    int id;
    int priority;
    struct job *next;
};

struct queue {
    struct job *head;
    int length;
};

int queue_push(struct queue *q, int id, int priority)
{
    struct job *j = malloc(sizeof(*j));
    if (!j)
        return -1;
    j->id = id;
    j->priority = priority;
    j->next = q->head;
    q->head = j;
    q->length++;
    return 0;
}

/* Drop every job below the given priority. */
void queue_prune(struct queue *q, int min_priority)
{
    struct job **link = &q->head;

    while (*link != NULL) {
        struct job *j = *link;
        if (j->priority < min_priority) {
            *link = j->next;
            free(j);
            q->length--;
        } else {
            link = &j->next;
        }
    }
}

void queue_clear(struct queue *q)
{
    queue_prune(q, 1 << 30);
}
