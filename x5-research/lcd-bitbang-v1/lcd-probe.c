typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;

#define REG32(a) (*(volatile uint32_t *)(a))

#define GPIO_BASE 0xb0010000
#define GPIO_STRIDE 0x100
#define GPIO_REG(port, offset) REG32(GPIO_BASE + (port) * GPIO_STRIDE + (offset))
#define GPIO_PIN  0x00
#define GPIO_DAT  0x10
#define GPIO_DATS 0x14
#define GPIO_DATC 0x18
#define GPIO_PES  0x34
#define GPIO_FUN  0x40
#define GPIO_FUNC 0x48
#define GPIO_SELC 0x58
#define GPIO_DIR  0x60
#define GPIO_DIRS 0x64

#define PORT_C 2
#define PORT_E 4
#define PORT_F 5

#define PIN_CS       (1u << 9)
#define PIN_CD       (1u << 18)
#define PIN_WR       (1u << 19)
#define PIN_RESET    (1u << 4)
#define PIN_POWER    (1u << 0)
#define DATA_MASK    0x000030fcu
#define CONTROL_MASK (PIN_CS | PIN_CD | PIN_WR)
#define TRACE ((volatile uint32_t *)0xa3f01000)

struct panel_register {
    uint16_t reg;
    uint16_t value;
    uint16_t delay_us;
};

static const struct panel_register panel_init[] = {
    {0x0003,0x0020,0},{0x0001,0x0000,0},{0x0002,0x0100,0},{0x0400,0x80c7,0},
    {0x0401,0x0000,0},{0x0403,0x0000,0},{0x06f4,0x0001,100},{0x0008,0x0880,0},
    {0x0009,0x8001,0},{0x000a,0x0001,0},{0x000d,0x8000,0},{0x0010,0x0018,0},
    {0x0021,0x0323,0},{0x0022,0x0203,0},{0x0023,0x0004,0},{0x0100,0x0030,0},
    {0x0101,0x4047,0},{0x0102,0x0193,0},{0x0105,0x0071,0},{0x0108,0x0000,0},
    {0x0300,0x0a01,0},{0x0301,0xef19,0},{0x0302,0x1609,100},{0x0303,0x0609,0},
    {0x0304,0x0000,0},{0x0305,0x0900,0},{0x0306,0xe916,0},{0x0307,0x190f,0},
    {0x0308,0x070a,0},{0x0309,0x0000,0},{0x0310,0x0a01,0},{0x0311,0xef19,0},
    {0x0312,0x1609,0},{0x0313,0x0609,0},{0x0314,0x0000,0},{0x0315,0x0900,0},
    {0x0316,0xe916,0},{0x0317,0x190f,100},{0x0318,0x070a,0},{0x0319,0x0000,0},
    {0x0320,0x0a01,0},{0x0321,0xef19,0},{0x0322,0x1609,0},{0x0323,0x0609,0},
    {0x0324,0x0000,0},{0x0325,0x0900,0},{0x0326,0xe916,0},{0x0327,0x190f,0},
    {0x0328,0x070a,0},{0x0329,0x0000,0},{0x0581,0x0006,0},{0x0583,0x003f,0},
    {0x0585,0x003a,0},{0x0589,0x0090,100},{0x0582,0x0001,0},{0x0584,0x003f,0},
    {0x0586,0x003f,0},{0x058a,0x0010,0},{0x0587,0x0001,0},{0x0588,0x001f,0},
    {0x0590,0x0000,0},{0x0591,0x0000,0},{0x0592,0x0000,0},{0x0593,0x001d,0},
    {0x0594,0x002a,0},{0x0595,0x004d,0},{0x0596,0x007a,0},{0x0597,0x00b1,0},
    {0x0598,0x00f2,200},{0x05a0,0x0001,0},{0x05a1,0x00ff,0},{0x05a2,0x0001,0},
    {0x05a3,0x0018,0},{0x0580,0x0003,0},{0x0606,0x0000,0},{0x010c,0x1711,0},
    {0x0111,0x0001,200},{0x0210,0x003c,0},{0x0211,0x01a3,0},{0x0212,0x0000,0},
    {0x0213,0x018f,0},{0x0200,0x01a3,0},{0x0201,0x0000,200},{0x0007,0x0100,200},
};

static void delay_loops(uint32_t loops)
{
    while (loops--)
        __asm__ volatile("nop");
}

static void udelay(unsigned us) { delay_loops(us * 200u); }
static void mdelay(unsigned ms) { delay_loops(ms * 200000u); }

static void gpio_output_mask(unsigned port, uint32_t mask)
{
    GPIO_REG(port, GPIO_FUNC) = mask;
    GPIO_REG(port, GPIO_SELC) = mask;
    GPIO_REG(port, GPIO_DIRS) = mask;
    GPIO_REG(port, GPIO_PES) = mask;
}

static void gpio_set(unsigned port, uint32_t mask, int high)
{
    GPIO_REG(port, high ? GPIO_DATS : GPIO_DATC) = mask;
}

static uint32_t map_data(uint8_t value)
{
    return ((uint32_t)(value & 0x3fu) << 2) |
           ((uint32_t)(value & 0xc0u) << 6);
}

static void bus_byte(uint8_t value, int data)
{
    GPIO_REG(PORT_C, GPIO_DATC) = DATA_MASK;
    GPIO_REG(PORT_C, GPIO_DATS) = map_data(value);
    gpio_set(PORT_C, PIN_CD, data);
    gpio_set(PORT_C, PIN_WR, 0);
    delay_loops(40);
    gpio_set(PORT_C, PIN_WR, 1);
    delay_loops(40);
}

static void command(uint16_t value)
{
    bus_byte(value >> 8, 0);
    bus_byte(value, 0);
}

static void data16(uint16_t value)
{
    bus_byte(value >> 8, 1);
    bus_byte(value, 1);
}

static void panel_write(uint16_t reg, uint16_t value)
{
    command(reg);
    data16(value);
}

static void save_stage(unsigned stage)
{
    TRACE[0] = 0x31424758u; /* "XGB1" */
    TRACE[1] = stage;
    TRACE[2] = GPIO_REG(PORT_C, GPIO_PIN);
    TRACE[3] = GPIO_REG(PORT_C, GPIO_DAT);
    TRACE[4] = GPIO_REG(PORT_C, GPIO_DIR);
    TRACE[5] = GPIO_REG(PORT_E, GPIO_PIN);
    TRACE[6] = GPIO_REG(PORT_F, GPIO_PIN);
    __asm__ volatile("sync" ::: "memory");
}

__attribute__((section(".text.start"))) int main(void)
{
    unsigned i;

    save_stage(0);
    gpio_output_mask(PORT_F, PIN_POWER);
    gpio_set(PORT_F, PIN_POWER, 1);
    gpio_output_mask(PORT_C, DATA_MASK | CONTROL_MASK);
    gpio_set(PORT_C, PIN_CS | PIN_CD | PIN_WR, 1);
    gpio_output_mask(PORT_E, PIN_RESET);
    gpio_set(PORT_E, PIN_RESET, 1);
    mdelay(10);
    gpio_set(PORT_E, PIN_RESET, 0);
    mdelay(10);
    gpio_set(PORT_E, PIN_RESET, 1);
    mdelay(20);
    gpio_set(PORT_C, PIN_CS, 0);
    save_stage(1);

    for (i = 0; i < sizeof(panel_init) / sizeof(panel_init[0]); ++i) {
        panel_write(panel_init[i].reg, panel_init[i].value);
        if (panel_init[i].delay_us)
            udelay(panel_init[i].delay_us);
    }
    save_stage(2);

    panel_write(0x0210, 180);
    panel_write(0x0211, 299);
    panel_write(0x0212, 140);
    panel_write(0x0213, 259);
    panel_write(0x0200, 299);
    panel_write(0x0201, 140);
    command(0x0202);
    for (i = 0; i < 120u * 120u; ++i) {
        uint16_t color = i % 120 < 40 ? 0xf800u :
                         (i % 120 < 80 ? 0x07e0u : 0x001fu);
        data16(color);
    }

    gpio_set(PORT_C, PIN_CS, 1);
    save_stage(3);
    return 0;
}
