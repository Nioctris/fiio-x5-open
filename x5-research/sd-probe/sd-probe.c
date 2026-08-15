typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;

#define REG16(a) (*(volatile uint16_t *)(a))
#define REG32(a) (*(volatile uint32_t *)(a))
#define REG8(a)  (*(volatile uint8_t *)(a))

#define GPIO_BASE       0xb0010000u
#define GPIO(port, off) REG32(GPIO_BASE + (port) * 0x100u + (off))
#define GPIO_PIN        0x00
#define GPIO_DAT        0x10
#define GPIO_DATS       0x14
#define GPIO_DATC       0x18
#define GPIO_PE         0x30
#define GPIO_PES        0x34
#define GPIO_PEC        0x38
#define GPIO_FUN        0x40
#define GPIO_FUNS       0x44
#define GPIO_FUNC       0x48
#define GPIO_SEL        0x50
#define GPIO_SELS       0x54
#define GPIO_SELC       0x58
#define GPIO_DIR        0x60
#define GPIO_DIRS       0x64
#define GPIO_DIRC       0x68
#define GPIO_TRG        0x70
#define GPIO_TRGS       0x74
#define GPIO_TRGC       0x78
#define GPIO_DS0        0xc0
#define GPIO_DS0S       0xc4
#define GPIO_DS0C       0xc8

#define MSC0_STRPCL REG16(0xb0021000u)
#define MSC1_STRPCL REG16(0xb0022000u)
#define MSC_CLOCK_STOP 1u
#define MSC1_BASE       0xb0022000u
#define MSC1_STAT       REG32(MSC1_BASE + 0x04)
#define MSC1_CLKRT      REG16(MSC1_BASE + 0x08)
#define MSC1_CMDAT      REG32(MSC1_BASE + 0x0c)
#define MSC1_IMASK      REG32(MSC1_BASE + 0x24)
#define MSC1_IREG       REG16(MSC1_BASE + 0x28)
#define MSC1_CMD        REG8(MSC1_BASE + 0x2c)
#define MSC1_ARG        REG32(MSC1_BASE + 0x30)
#define MSC1_RES        REG16(MSC1_BASE + 0x34)
#define MSC1_LPM        REG32(MSC1_BASE + 0x40)
#define MSC_RESET       8u
#define MSC_START       6u
#define MSC_END_CMD     4u
#define MSC_RESETTING   (1u << 15)
#define MSC_CLK_ENABLED (1u << 8)

#define CPM_CPCCR       REG32(0xb0000000u)
#define CPM_CLKGR0      REG32(0xb0000020u)
#define CPM_MSCCDR      REG32(0xb0000068u)
#define CPM_CE          (1u << 22)
#define CPM_MSC1_GATE   (1u << 11)

#define RESULT ((volatile struct probe_result *)0xa3f02000u)

struct bus
{
    uint32_t port;
    uint32_t d0;
    uint32_t clk;
    uint32_t cmd;
    uint32_t mask;
};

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

struct bus_result
{
    uint32_t id;
    uint32_t pre_pin;
    uint32_t external_pin;
    uint32_t gpio_pin;
    uint32_t warm_pin;
    uint32_t cmd0_pin;
    uint32_t cmd8_drive_pin;
    uint32_t release_pin;
    uint32_t end_pin;
    uint32_t response_bits;
    uint32_t waited;
    uint32_t transitions;
    uint32_t response_hi;
    uint32_t response_lo;
    uint32_t cmd_samples[4];
    uint32_t d0_samples[4];
};

struct probe_result
{
    uint32_t magic;
    uint32_t version;
    uint32_t pb_pin;
    uint32_t pf_pin;
    struct bus_result pd;
    struct bus_result pe;
    uint32_t done;
};

static void delay_half_clock(void)
{
    volatile unsigned int count = 900;
    while (count--)
        __asm__ volatile("nop");
}

static void set_bits(uint32_t port, uint32_t set_off, uint32_t clear_off,
                     uint32_t value, uint32_t mask)
{
    GPIO(port, set_off) = value & mask;
    GPIO(port, clear_off) = ~value & mask;
}

static void save_gpio(const struct bus *bus, struct gpio_state *saved)
{
    saved->dat = GPIO(bus->port, GPIO_DAT);
    saved->pe = GPIO(bus->port, GPIO_PE);
    saved->fun = GPIO(bus->port, GPIO_FUN);
    saved->sel = GPIO(bus->port, GPIO_SEL);
    saved->dir = GPIO(bus->port, GPIO_DIR);
    saved->trg = GPIO(bus->port, GPIO_TRG);
    saved->ds0 = GPIO(bus->port, GPIO_DS0);
}

static void restore_gpio(const struct bus *bus, const struct gpio_state *saved)
{
    set_bits(bus->port, GPIO_DATS, GPIO_DATC, saved->dat, bus->mask);
    set_bits(bus->port, GPIO_PES, GPIO_PEC, saved->pe, bus->mask);
    set_bits(bus->port, GPIO_FUNS, GPIO_FUNC, saved->fun, bus->mask);
    set_bits(bus->port, GPIO_SELS, GPIO_SELC, saved->sel, bus->mask);
    set_bits(bus->port, GPIO_DIRS, GPIO_DIRC, saved->dir, bus->mask);
    set_bits(bus->port, GPIO_TRGS, GPIO_TRGC, saved->trg, bus->mask);
    set_bits(bus->port, GPIO_DS0S, GPIO_DS0C, saved->ds0, bus->mask);
}

static void gpio_output(const struct bus *bus, uint32_t bit)
{
    GPIO(bus->port, GPIO_FUNC) = bit;
    GPIO(bus->port, GPIO_SELC) = bit;
    GPIO(bus->port, GPIO_DIRS) = bit;
    GPIO(bus->port, GPIO_PES) = bit;
}

static void gpio_input_pull(const struct bus *bus, uint32_t bit)
{
    GPIO(bus->port, GPIO_FUNC) = bit;
    GPIO(bus->port, GPIO_SELC) = bit;
    GPIO(bus->port, GPIO_DIRC) = bit;
    GPIO(bus->port, GPIO_PEC) = bit;
}

static void clock(const struct bus *bus)
{
    delay_half_clock();
    GPIO(bus->port, GPIO_DATS) = bus->clk;
    delay_half_clock();
    GPIO(bus->port, GPIO_DATC) = bus->clk;
}

static void send_packet(const struct bus *bus, const uint8_t *packet)
{
    unsigned int byte;
    uint32_t mask;

    gpio_output(bus, bus->cmd);
    for (byte = 0; byte < 6; ++byte)
        for (mask = 0x80; mask != 0; mask >>= 1)
        {
            if (packet[byte] & mask)
                GPIO(bus->port, GPIO_DATS) = bus->cmd;
            else
                GPIO(bus->port, GPIO_DATC) = bus->cmd;
            clock(bus);
        }
    GPIO(bus->port, GPIO_DATS) = bus->cmd;
}

static void sample_response(const struct bus *bus,
                            volatile struct bus_result *result)
{
    uint32_t response_hi = 0;
    uint32_t response_lo = 0;
    unsigned int response_bits = 0;
    unsigned int previous = 1;
    unsigned int waited;

    for (waited = 0; waited < 256 && response_bits < 48; ++waited)
    {
        uint32_t pin;
        unsigned int cmd;
        unsigned int d0;

        delay_half_clock();
        GPIO(bus->port, GPIO_DATS) = bus->clk;
        delay_half_clock();
        pin = GPIO(bus->port, GPIO_PIN);
        GPIO(bus->port, GPIO_DATC) = bus->clk;
        cmd = (pin & bus->cmd) != 0;
        d0 = (pin & bus->d0) != 0;

        if (waited < 128)
        {
            unsigned int word = waited / 32;
            result->cmd_samples[word] =
                (result->cmd_samples[word] << 1) | cmd;
            result->d0_samples[word] =
                (result->d0_samples[word] << 1) | d0;
        }
        if (cmd != previous)
            ++result->transitions;
        previous = cmd;

        if (response_bits == 0 && cmd != 0)
            continue;
        response_hi = (response_hi << 1) | (response_lo >> 31);
        response_lo = (response_lo << 1) | cmd;
        ++response_bits;
    }

    result->response_bits = response_bits;
    result->waited = waited;
    result->response_hi = response_hi;
    result->response_lo = response_lo;
}

static void probe_bus(const struct bus *bus, uint32_t id,
                      volatile struct bus_result *result)
{
    static const uint8_t cmd0[6] = { 0x40, 0, 0, 0, 0, 0x95 };
    static const uint8_t cmd8[6] = { 0x48, 0, 0, 1, 0xaa, 0x87 };
    struct gpio_state saved;
    unsigned int i;

    result->id = id;
    result->pre_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;
    save_gpio(bus, &saved);

    gpio_input_pull(bus, bus->cmd);
    gpio_input_pull(bus, bus->d0);
    GPIO(bus->port, GPIO_PES) = bus->cmd | bus->d0;
    result->external_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;

    gpio_output(bus, bus->clk);
    gpio_output(bus, bus->cmd);
    gpio_input_pull(bus, bus->d0);
    GPIO(bus->port, GPIO_DATC) = bus->clk;
    GPIO(bus->port, GPIO_DATS) = bus->cmd;
    GPIO(bus->port, GPIO_PEC) = bus->cmd | bus->d0;
    result->gpio_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;

    for (i = 0; i < 80; ++i)
        clock(bus);
    result->warm_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;
    send_packet(bus, cmd0);
    result->cmd0_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;
    for (i = 0; i < 16; ++i)
        clock(bus);
    send_packet(bus, cmd8);
    result->cmd8_drive_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;

    gpio_input_pull(bus, bus->cmd);
    result->release_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;
    sample_response(bus, result);
    result->end_pin = GPIO(bus->port, GPIO_PIN) & bus->mask;
    restore_gpio(bus, &saved);
}

__attribute__((section(".text.start"))) int main(void)
{
    static const struct bus pd =
        { 3, 1u << 20, 1u << 24, 1u << 25, 0x03f00000u };
    static const struct bus pe =
        { 4, 1u << 20, 1u << 28, 1u << 29, 0x30f00000u };
    unsigned int i;

    for (i = 0; i < sizeof(*RESULT) / sizeof(uint32_t); ++i)
        ((volatile uint32_t *)RESULT)[i] = 0;
    RESULT->magic = 0x53445031u; /* SDP1 */
    RESULT->version = 1;
    RESULT->pb_pin = GPIO(1, GPIO_PIN);
    RESULT->pf_pin = GPIO(5, GPIO_PIN);

    MSC0_STRPCL = MSC_CLOCK_STOP;
    MSC1_STRPCL = MSC_CLOCK_STOP;
    probe_bus(&pd, 0x50440001u, &RESULT->pd);
    probe_bus(&pe, 0x50450000u, &RESULT->pe);
    RESULT->done = 0x444f4e45u; /* DONE */
    __asm__ volatile("sync" ::: "memory");
    return 0;
}
