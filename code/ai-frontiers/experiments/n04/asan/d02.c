#include "c02.c"
int main(void){struct sample_window *w=window_new(8);int16_t cap[32]={0};window_fill(w,cap,32);window_free(w);return 0;}
