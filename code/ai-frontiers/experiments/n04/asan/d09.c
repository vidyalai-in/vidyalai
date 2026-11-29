#include "c09.c"
int main(void){struct timer_list l={0};timers_add(&l,1,5);timers_add(&l,2,50);timers_expire(&l,10);return 0;}
