#include "c05.c"
int main(void){uint8_t buf[36]={0};uint32_t count=(1u<<27)+1;memcpy(buf,&count,4);struct table *t=table_load(buf,sizeof buf);table_free(t);return 0;}
