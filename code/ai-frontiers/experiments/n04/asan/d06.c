#include "c06.c"
int main(void){FILE *f=tmpfile();int w=65536,h=16384;fwrite(&w,4,1,f);fwrite(&h,4,1,f);rewind(f);struct image *img=image_read(f);(void)img;return 0;}
