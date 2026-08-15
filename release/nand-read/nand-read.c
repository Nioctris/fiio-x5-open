typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;

#define REG8(a)  (*(volatile uint8_t *)(a))
#define REG16(a) (*(volatile uint16_t *)(a))
#define REG32(a) (*(volatile uint32_t *)(a))

#define CPM_CLKGR0 REG32(0xb0000020)
#define GPIO(port, offset) REG32(0xb0010000 + (port) * 0x100 + (offset))
#define NEMC_SMCR1 REG32(0xb3410014)
#define NEMC_NFCSR REG32(0xb3410050)
#define NEMC_PNCR REG32(0xb3410100)
#define NEMC_PNDR REG32(0xb3410104)
#define NAND_DATA REG16(0xba000000)
#define NAND_CMD  REG8(0xba400000)
#define NAND_ADDR REG8(0xba800000)

#define PARAM ((volatile uint32_t *)0xf4003cf0)
#define RESULT ((volatile uint16_t *)0xf4003d00)
#define STATUS ((volatile uint32_t *)0xf4003f00)
#define PARAM_MAGIC 0x4e524450
#define STATUS_MAGIC 0x4e524452

struct gpio_state {
    uint32_t fun;
    uint32_t sel;
    uint32_t dir;
    uint32_t trg;
    uint32_t pe;
};

static void save_gpio(unsigned port, struct gpio_state *state)
{
    state->fun = GPIO(port, 0x40);
    state->sel = GPIO(port, 0x50);
    state->dir = GPIO(port, 0x60);
    state->trg = GPIO(port, 0x70);
    state->pe = GPIO(port, 0x30);
}

static void restore_field(unsigned port, unsigned set_offset,
                          unsigned clear_offset, uint32_t mask,
                          uint32_t value)
{
    GPIO(port, clear_offset) = mask;
    GPIO(port, set_offset) = value & mask;
}

static void restore_gpio(unsigned port, uint32_t mask,
                         const struct gpio_state *state)
{
    restore_field(port, 0x44, 0x48, mask, state->fun);
    restore_field(port, 0x54, 0x58, mask, state->sel);
    restore_field(port, 0x64, 0x68, mask, state->dir);
    restore_field(port, 0x74, 0x78, mask, state->trg);
    restore_field(port, 0x34, 0x38, mask, state->pe);
}

static void configure_nand_pins(void)
{
    const uint32_t port_a_bus = 0x000cffff;
    const uint32_t port_a_cs = 0x00200000;
    const uint32_t port_a_ready = 0x00100000;
    const uint32_t port_b_latches = 0x00000003;

    GPIO(0, 0x44) = port_a_bus | port_a_cs;
    GPIO(0, 0x58) = port_a_bus | port_a_cs;
    GPIO(0, 0x78) = port_a_bus | port_a_cs;
    GPIO(0, 0x34) = port_a_bus | port_a_cs;
    GPIO(1, 0x44) = port_b_latches;
    GPIO(1, 0x58) = port_b_latches;
    GPIO(1, 0x78) = port_b_latches;
    GPIO(1, 0x34) = port_b_latches;
    GPIO(0, 0x48) = port_a_ready;
    GPIO(0, 0x58) = port_a_ready;
    GPIO(0, 0x68) = port_a_ready;
    GPIO(0, 0x34) = port_a_ready;
}

__attribute__((section(".text.start"))) int main(void)
{
    struct gpio_state gpio_a;
    struct gpio_state gpio_b;
    uint32_t old_clkgr0 = CPM_CLKGR0;
    uint32_t old_smcr1 = NEMC_SMCR1;
    uint32_t old_nfcsr = NEMC_NFCSR;
    uint32_t old_pncr = NEMC_PNCR;
    uint32_t page = PARAM[1];
    uint32_t column = PARAM[2];
    uint32_t request_count = PARAM[3];
    uint32_t count = request_count & 0xffffu;
    uint32_t use_pn = request_count >> 31;
    uint32_t timeout = 0;
    unsigned i;

    STATUS[0] = 0;
    if (PARAM[0] != PARAM_MAGIC || (request_count & 0x7fff0000u) ||
        !count || count > 512 ||
        ((count | column) & 1u)) {
        STATUS[1] = 1;
        return -1;
    }

    save_gpio(0, &gpio_a);
    save_gpio(1, &gpio_b);
    CPM_CLKGR0 = old_clkgr0 & ~1u;
    configure_nand_pins();
    NEMC_SMCR1 = 0x0d444440;
    NEMC_NFCSR = old_nfcsr | 3u;

    NAND_CMD = 0x00;
    column >>= 1;
    NAND_ADDR = column & 0xff;
    NAND_ADDR = (column >> 8) & 0xff;
    NAND_ADDR = page & 0xff;
    NAND_ADDR = (page >> 8) & 0xff;
    NAND_ADDR = (page >> 16) & 0xff;
    NAND_CMD = 0x30;

    /* PA20 does not expose the busy edge reliably in USB boot mode. */
    for (i = 0; i < 10000; ++i)
        __asm__ volatile("nop");
    timeout = 1000000;
    while (!(GPIO(0, 0x00) & 0x00100000) && --timeout)
        ;
    if (timeout) {
        if (use_pn)
            NEMC_PNCR = 3;
        for (i = 0; i < count / 2; ++i)
            RESULT[i] = NAND_DATA;
        if (use_pn)
            NEMC_PNCR = 0;
    }

    if (use_pn)
        NEMC_PNCR = 2;
    NEMC_PNCR = old_pncr;
    NEMC_NFCSR = old_nfcsr;
    NEMC_SMCR1 = old_smcr1;
    restore_gpio(0, 0x003cffff, &gpio_a);
    restore_gpio(1, 0x00000003, &gpio_b);
    CPM_CLKGR0 = old_clkgr0;

    STATUS[0] = STATUS_MAGIC;
    STATUS[1] = timeout;
    STATUS[2] = page;
    STATUS[3] = count;
    return timeout ? 0 : -2;
}
