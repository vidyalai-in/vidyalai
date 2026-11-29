#include "c08.c"
int main(void){static struct blob_store s;uint8_t in[64]={1},out[64];store_append(&s,in,64);return store_read(&s,0xFFFFFFF0u,0x20,out);}
