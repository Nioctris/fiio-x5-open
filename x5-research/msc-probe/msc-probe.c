typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;

#define REG8(a)  (*(volatile uint8_t *)(a))
#define REG16(a) (*(volatile uint16_t *)(a))
#define REG32(a) (*(volatile uint32_t *)(a))

#define GPIO_D_BASE 0xb0010300u
#define GPIO_PIN    REG32(GPIO_D_BASE + 0x00)
#define GPIO_DAT    REG32(GPIO_D_BASE + 0x10)
#define GPIO_DATS   REG32(GPIO_D_BASE + 0x14)
#define GPIO_DATC   REG32(GPIO_D_BASE + 0x18)
#define GPIO_PE     REG32(GPIO_D_BASE + 0x30)
#define GPIO_PES    REG32(GPIO_D_BASE + 0x34)
#define GPIO_PEC    REG32(GPIO_D_BASE + 0x38)
#define GPIO_FUN    REG32(GPIO_D_BASE + 0x40)
#define GPIO_FUNS   REG32(GPIO_D_BASE + 0x44)
#define GPIO_FUNC   REG32(GPIO_D_BASE + 0x48)
#define GPIO_SEL    REG32(GPIO_D_BASE + 0x50)
#define GPIO_SELS   REG32(GPIO_D_BASE + 0x54)
#define GPIO_SELC   REG32(GPIO_D_BASE + 0x58)
#define GPIO_DIR    REG32(GPIO_D_BASE + 0x60)
#define GPIO_DIRS   REG32(GPIO_D_BASE + 0x64)
#define GPIO_DIRC   REG32(GPIO_D_BASE + 0x68)
#define GPIO_TRG    REG32(GPIO_D_BASE + 0x70)
#define GPIO_TRGS   REG32(GPIO_D_BASE + 0x74)
#define GPIO_TRGC   REG32(GPIO_D_BASE + 0x78)
#define GPIO_DS0    REG32(GPIO_D_BASE + 0xc0)
#define GPIO_DS0S   REG32(GPIO_D_BASE + 0xc4)
#define GPIO_DS0C   REG32(GPIO_D_BASE + 0xc8)
#define MSC1_PINS   0x03100000u
#define MSC1_FULL_PINS 0x03f00000u
#define MSC1_D0     (1u << 20)
#define MSC1_CLK    (1u << 24)
#define MSC1_CMD    (1u << 25)

#define MSC_BASE    0xb0022000u
#define MSC_STRPCL  REG16(MSC_BASE + 0x00)
#define MSC_STAT    REG32(MSC_BASE + 0x04)
#define MSC_CLKRT   REG16(MSC_BASE + 0x08)
#define MSC_CMDAT   REG32(MSC_BASE + 0x0c)
#define MSC_RESTO   REG16(MSC_BASE + 0x10)
#define MSC_IMASK   REG32(MSC_BASE + 0x24)
#define MSC_IREG    REG16(MSC_BASE + 0x28)
#define MSC_CMD     REG8(MSC_BASE + 0x2c)
#define MSC_ARG     REG32(MSC_BASE + 0x30)
#define MSC_RES     REG16(MSC_BASE + 0x34)
#define MSC_LPM     REG32(MSC_BASE + 0x40)

#define CPM_CPCCR   REG32(0xb0000000u)
#define CPM_CLKGR0  REG32(0xb0000020u)
#define CPM_MSCCDR  REG32(0xb0000068u)

#define RESULT ((volatile struct probe_result *)0xa3f02400u)

static unsigned int clear_all_irqs;
static unsigned int unmask_end_cmd;

struct gpio_state
{
    uint32_t dat;
    uint32_t pe;
    uint32_t fun;
    uint32_t sel;
    uint32_t dir;
    uint32_t trg;
    uint32_t ds0;
};

struct command_result
{
    uint32_t command;
    uint32_t cmdat;
    uint32_t init_loops;
    uint32_t init_stat;
    uint32_t init_ireg;
    uint32_t loops;
    uint32_t stat;
    uint32_t ireg;
    uint32_t res0;
    uint32_t res1;
    uint32_t res2;
    uint32_t pin;
    uint32_t samples;
    uint32_t clk_edges;
    uint32_t cmd_edges;
    uint32_t wire_hi;
    uint32_t wire_lo;
};

struct probe_result
{
    uint32_t magic;
    uint32_t version;
    uint32_t before_clkgr;
    uint32_t before_msccdr;
    struct command_result command[15];
    uint32_t done;
};

static void restore_bits(volatile uint32_t *set, volatile uint32_t *clear,
                         uint32_t value)
{
    *set = value & MSC1_FULL_PINS;
    *clear = ~value & MSC1_FULL_PINS;
}

static void stop_clock(void)
{
    unsigned int timeout = 1000000;
    MSC_STRPCL = 1;
    while ((MSC_STAT & (1u << 8)) && --timeout)
        ;
}

static void spin(unsigned int count)
{
    volatile unsigned int pause;
    for (pause = 0; pause < count; ++pause)
        __asm__ volatile("nop");
}

static void __attribute__((unused)) idle_clock_window(unsigned int count)
{
    MSC_LPM = 0;
    MSC_STRPCL = 2;
    spin(count);
    stop_clock();
    MSC_LPM = 1;
}

static void gpio_clock(void)
{
    spin(900);
    GPIO_DATS = MSC1_CLK;
    spin(900);
    GPIO_DATC = MSC1_CLK;
}

static void gpio_send(const uint8_t packet[6])
{
    unsigned int byte;
    uint32_t mask;

    GPIO_DIRS = MSC1_CMD;
    for (byte = 0; byte < 6; ++byte)
        for (mask = 0x80; mask; mask >>= 1)
        {
            if (packet[byte] & mask)
                GPIO_DATS = MSC1_CMD;
            else
                GPIO_DATC = MSC1_CMD;
            gpio_clock();
        }
    GPIO_DATS = MSC1_CMD;
}

static void __attribute__((unused)) bitbang_prime(
        volatile struct command_result *result)
{
    static const uint8_t cmd0[6] = { 0x40, 0, 0, 0, 0, 0x95 };
    static const uint8_t cmd8[6] = { 0x48, 0, 0, 1, 0xaa, 0x87 };
    uint32_t hi = 0, lo = 0;
    unsigned int bits = 0, waited;

    stop_clock();
    GPIO_FUNC = MSC1_PINS;
    GPIO_SELC = MSC1_PINS;
    GPIO_DIRS = MSC1_CLK | MSC1_CMD;
    GPIO_DIRC = MSC1_D0;
    GPIO_DATC = MSC1_CLK;
    GPIO_DATS = MSC1_CMD;
    GPIO_PES = MSC1_CLK | MSC1_CMD;
    GPIO_PEC = MSC1_D0 | MSC1_CMD;

    for (waited = 0; waited < 80; ++waited)
        gpio_clock();
    gpio_send(cmd0);
    for (waited = 0; waited < 16; ++waited)
        gpio_clock();
    gpio_send(cmd8);
    GPIO_DIRC = MSC1_CMD;

    for (waited = 0; waited < 256 && bits < 48; ++waited)
    {
        unsigned int bit;
        spin(900);
        GPIO_DATS = MSC1_CLK;
        spin(900);
        bit = (GPIO_PIN & MSC1_CMD) != 0;
        GPIO_DATC = MSC1_CLK;
        if (bits == 0 && bit)
            continue;
        hi = (hi << 1) | (lo >> 31);
        lo = (lo << 1) | bit;
        ++bits;
    }

    result->command = 8;
    result->cmdat = 0xbb;
    result->loops = waited;
    result->samples = bits;
    result->wire_hi = hi;
    result->wire_lo = lo;
    result->pin = GPIO_PIN;
}

static uint8_t sd_crc7(const uint8_t *data, unsigned int count)
{
    uint8_t crc = 0;
    unsigned int byte, bit;

    for (byte = 0; byte < count; ++byte)
    {
        uint8_t value = data[byte];
        for (bit = 0; bit < 8; ++bit)
        {
            crc <<= 1;
            if ((value ^ crc) & 0x80)
                crc ^= 0x09;
            value <<= 1;
        }
    }
    return (crc << 1) | 1;
}

static void __attribute__((unused)) bitbang_command(
        uint8_t command, uint32_t argument,
        volatile struct command_result *result)
{
    uint8_t packet[6];
    uint32_t hi = 0, lo = 0;
    unsigned int bits = 0, waited;

    packet[0] = 0x40 | command;
    packet[1] = argument >> 24;
    packet[2] = argument >> 16;
    packet[3] = argument >> 8;
    packet[4] = argument;
    packet[5] = sd_crc7(packet, 5);
    gpio_send(packet);
    GPIO_DIRC = MSC1_CMD;

    for (waited = 0; waited < 256 && bits < 48; ++waited)
    {
        unsigned int value;
        spin(900);
        GPIO_DATS = MSC1_CLK;
        spin(900);
        value = (GPIO_PIN & MSC1_CMD) != 0;
        GPIO_DATC = MSC1_CLK;
        if (bits == 0 && value)
            continue;
        hi = (hi << 1) | (lo >> 31);
        lo = (lo << 1) | value;
        ++bits;
    }
    for (waited = 0; waited < 16; ++waited)
        gpio_clock();

    result->command = command;
    result->cmdat = packet[5];
    result->loops = waited;
    result->samples = bits;
    result->wire_hi = hi;
    result->wire_lo = lo;
    result->pin = GPIO_PIN;
}

static void reset_controller(unsigned int auto_clock)
{
    unsigned int timeout = 1000000;
    MSC_STRPCL = 8;
    while ((MSC_STAT & (1u << 15)) && --timeout)
        ;
    MSC_IMASK = 0xffff;
    MSC_IREG = 0xffff;
    MSC_RESTO = 0xffff;
    MSC_LPM = 1;
    MSC_CLKRT = 7; /* Stock FiiO initialization runs at about 187.5 kHz. */
    if (auto_clock)
        MSC_STRPCL = 2;
    else
        stop_clock();
}

static void reset_controller_only(void)
{
    unsigned int timeout = 1000000;

    MSC_STRPCL = 8;
    while ((MSC_STAT & (1u << 15)) && --timeout)
        ;
}

static unsigned int send_command(uint8_t command, uint32_t argument,
                                 uint32_t cmdat, unsigned int mode,
                                 volatile struct command_result *trace)
{
    unsigned int timeout = 1000000;
    unsigned int previous_clk = (GPIO_PIN >> 24) & 1;
    unsigned int previous_cmd = (GPIO_PIN >> 25) & 1;
    if (mode == 0)
        stop_clock();
    if (clear_all_irqs)
        MSC_IREG = 0xffff;
    else
        MSC_IREG &= ~4u;
    if (unmask_end_cmd)
        MSC_IMASK &= ~4u;
    MSC_CMD = command;
    MSC_ARG = argument;
    MSC_CMDAT = cmdat;
    MSC_STRPCL = mode == 1 ? 4 : 6;
    while (!(MSC_IREG & 4) && --timeout)
    {
        uint32_t pin = GPIO_PIN;
        unsigned int clk = (pin >> 24) & 1;
        unsigned int cmd = (pin >> 25) & 1;

        if (trace != (void *)0)
        {
            ++trace->samples;
            if (clk != previous_clk)
                ++trace->clk_edges;
            if (cmd != previous_cmd)
                ++trace->cmd_edges;
            if (clk && !previous_clk &&
                ((cmdat & 0x80) ? trace->clk_edges > 160 :
                                  trace->clk_edges <= 128))
            {
                trace->wire_hi = (trace->wire_hi << 1) |
                                 (trace->wire_lo >> 31);
                trace->wire_lo = (trace->wire_lo << 1) | cmd;
            }
        }
        previous_clk = clk;
        previous_cmd = cmd;
    }
    return timeout;
}

static void __attribute__((unused)) probe_command(uint8_t command, uint32_t argument, uint32_t cmdat,
                          volatile struct command_result *result)
{
    volatile unsigned int pause;

    reset_controller(0);
    result->init_loops = send_command(0, 0, 0x80, 0, (void *)0);
    result->init_stat = MSC_STAT;
    result->init_ireg = MSC_IREG;
    for (pause = 0; pause < 200000; ++pause)
        ;

    result->command = command;
    result->cmdat = cmdat;
    result->loops = send_command(command, argument, cmdat, 0, result);
    result->stat = MSC_STAT;
    result->ireg = MSC_IREG;
    result->res0 = MSC_RES;
    result->res1 = MSC_RES;
    result->res2 = MSC_RES;
    result->pin = GPIO_PIN;
    stop_clock();
}

static void __attribute__((unused)) probe_init(volatile struct command_result *result)
{
    reset_controller(0);
    result->command = 0;
    result->cmdat = 0x80;
    result->loops = send_command(0, 0, 0x80, 0, result);
    result->stat = MSC_STAT;
    result->ireg = MSC_IREG;
    result->pin = GPIO_PIN;
    stop_clock();
}

static void capture_command(uint8_t command, uint32_t argument,
                            uint32_t cmdat, unsigned int mode,
                            unsigned int read_delay,
                            volatile struct command_result *result)
{
    volatile unsigned int pause;

    result->command = command;
    result->cmdat = cmdat;
    result->loops = send_command(command, argument, cmdat, mode, result);
    result->stat = MSC_STAT;
    result->ireg = MSC_IREG;
    for (pause = 0; pause < read_delay; ++pause)
        ;
    if (cmdat != 0x80)
    {
        result->res0 = MSC_RES;
        result->res1 = MSC_RES;
        result->res2 = MSC_RES;
    }
    result->pin = GPIO_PIN;
}

static void __attribute__((unused)) probe_sequence(volatile struct command_result *result,
                           unsigned int rockbox_start,
                           unsigned int read_delay)
{
    volatile unsigned int pause;

    reset_controller(rockbox_start);
    capture_command(0, 0, 0x80, rockbox_start ? 2 : 0,
                    read_delay, &result[0]);
    for (pause = 0; pause < 200000; ++pause)
        ;
    capture_command(8, 0x1aa, 7, rockbox_start ? 2 : 0,
                    read_delay, &result[1]);
    capture_command(55, 0, 1, rockbox_start ? 2 : 0,
                    read_delay, &result[2]);
    stop_clock();
}

static void probe_controller_sequence(volatile struct command_result *result)
{
    reset_controller(0);
    capture_command(0, 0, 0x80, 0, 0, &result[0]);
    spin(200000);
    capture_command(8, 0x1aa, 7, 0, 0, &result[1]);
    spin(200000);
    capture_command(55, 0, 1, 0, 0, &result[2]);
    capture_command(41, 0x40ff8000u, 3, 0, 0, &result[3]);
    stop_clock();
}

static void __attribute__((unused)) probe_stock_sequence(
        volatile struct command_result *result)
{
    reset_controller_only();
    MSC_LPM = 1;
    MSC_RESTO = 0xffff;
    MSC_IMASK = 0xffff;
    MSC_IREG = 0xffff;

    reset_controller_only();
    MSC_IMASK = 0xffff;
    MSC_IREG = 0xffff;
    CPM_MSCCDR = 0x80000017u;
    CPM_CPCCR |= 1u << 22;
    MSC_CLKRT = 7;

    unmask_end_cmd = 1;
    capture_command(0, 0, 0x80, 2, 0, &result[0]);
    spin(200000);
    capture_command(8, 0x1aa, 7, 2, 0, &result[1]);
    spin(200000);
    capture_command(55, 0, 1, 2, 0, &result[2]);
    capture_command(41, 0x40ff8000u, 3, 2, 0, &result[3]);
    unmask_end_cmd = 0;
    stop_clock();
}

__attribute__((section(".text.start"))) int main(void)
{
    struct gpio_state gpio;
    uint32_t clkgr = CPM_CLKGR0;
    uint32_t msccdr = CPM_MSCCDR;
    unsigned int i;

    for (i = 0; i < sizeof(*RESULT) / sizeof(uint32_t); ++i)
        ((volatile uint32_t *)RESULT)[i] = 0;
    RESULT->magic = 0x4d534331u; /* MSC1 */
    RESULT->version = 12;
    RESULT->before_clkgr = clkgr;
    RESULT->before_msccdr = msccdr;

    gpio.dat = GPIO_DAT;
    gpio.pe = GPIO_PE;
    gpio.fun = GPIO_FUN;
    gpio.sel = GPIO_SEL;
    gpio.dir = GPIO_DIR;
    gpio.trg = GPIO_TRG;
    gpio.ds0 = GPIO_DS0;

    CPM_MSCCDR = 0x80000017u; /* 24 MHz parent, about 187.5 kHz at CLKRT=7. */
    CPM_CPCCR |= 1u << 22;
    CPM_CLKGR0 &= ~(1u << 11);
    spin(1000000); /* Let a changed parent/divider settle before MSC reset. */
    GPIO_FUNS = MSC1_FULL_PINS;
    GPIO_TRGC = MSC1_FULL_PINS;
    GPIO_SELC = MSC1_FULL_PINS;
    GPIO_PES = MSC1_FULL_PINS;
    GPIO_DS0S = MSC1_FULL_PINS;

    clear_all_irqs = 1;
    GPIO_PEC = MSC1_CMD | MSC1_D0;
    RESULT->command[0].init_stat = GPIO_PE;
    RESULT->command[0].init_ireg = GPIO_PIN;
    probe_controller_sequence(&RESULT->command[0]);

    GPIO_PEC = MSC1_FULL_PINS & ~MSC1_CLK;
    RESULT->command[4].init_stat = GPIO_PE;
    RESULT->command[4].init_ireg = GPIO_PIN;
    probe_controller_sequence(&RESULT->command[4]);

    bitbang_prime(&RESULT->command[8]);
    bitbang_command(55, 0, &RESULT->command[9]);
    bitbang_command(41, 0x40ff8000u, &RESULT->command[10]);

    CPM_CLKGR0 = clkgr;
    CPM_MSCCDR = msccdr;
    restore_bits(&GPIO_DATS, &GPIO_DATC, gpio.dat);
    restore_bits(&GPIO_PES, &GPIO_PEC, gpio.pe);
    restore_bits(&GPIO_FUNS, &GPIO_FUNC, gpio.fun);
    restore_bits(&GPIO_SELS, &GPIO_SELC, gpio.sel);
    restore_bits(&GPIO_DIRS, &GPIO_DIRC, gpio.dir);
    restore_bits(&GPIO_TRGS, &GPIO_TRGC, gpio.trg);
    restore_bits(&GPIO_DS0S, &GPIO_DS0C, gpio.ds0);

    RESULT->done = 0x444f4e45u;
    __asm__ volatile("sync" ::: "memory");
    /* The resident hwstub entry safely reinitializes itself when already in TCSM. */
    ((void (*)(void))0xf4000000u)();
    for (;;)
        ;
}
