#include "c07.c"
int main(void){static uint8_t p[65530];struct frame *fr=frame_build(p,sizeof p,1);frame_free(fr);return 0;}
