#include "c11.c"
int main(void){struct strbuf sb={0};strbuf_append(&sb,"0123456789012345678901234567890123456789012345678901234567");strbuf_add_header(&sb,"host","example.com");return 0;}
