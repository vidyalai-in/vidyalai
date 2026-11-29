#include <stdio.h>
#include <string.h>

#define MAX_ARGS 8
#define LINE_MAX_LEN 256

struct command {
    int argc;
    char *argv[MAX_ARGS];
    char line[LINE_MAX_LEN];
};

int command_parse(struct command *cmd, const char *input)
{
    char *tok;

    if (strlen(input) >= sizeof(cmd->line))
        return -1;
    strcpy(cmd->line, input);

    cmd->argc = 0;
    tok = strtok(cmd->line, " \t\n");
    while (tok != NULL) {
        if (cmd->argc > MAX_ARGS - 1) /*@BUG*/
            break;
        cmd->argv[cmd->argc++] = tok;
        tok = strtok(NULL, " \t\n");
    }
    cmd->argv[cmd->argc] = NULL; /*@BUG*/
    return cmd->argc;
}

int main(void)
{
    struct command cmd;
    char buf[LINE_MAX_LEN];

    while (fgets(buf, sizeof(buf), stdin)) {
        int n = command_parse(&cmd, buf);
        if (n > 0)
            printf("%s with %d args\n", cmd.argv[0], n - 1);
    }
    return 0;
}
