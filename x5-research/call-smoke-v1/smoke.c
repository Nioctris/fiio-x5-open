typedef unsigned int uint32_t;

#define TRACE ((volatile uint32_t *)0xa3f01000)

__attribute__((section(".text.start"))) int main(void)
{
    TRACE[0] = 0x314b4d53u; /* "SMK1" */
    TRACE[1] = 0x13579bdfu;
    __asm__ volatile("sync" ::: "memory");
    return 0;
}
