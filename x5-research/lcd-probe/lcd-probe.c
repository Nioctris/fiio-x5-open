typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;

#define REG8(a)  (*(volatile uint8_t *)(a))
#define REG32(a) (*(volatile uint32_t *)(a))

#define CPM_CLKGR0 REG32(0xb0000020)
#define CPM_LPCDR  REG32(0xb0000064)
#define OST_COUNT  REG32(0xb00020e4)

#define GPIO_BASE 0xb0010000
#define GPIO_PORT_STRIDE 0x100
#define GPIO_REG(port, offset) REG32(GPIO_BASE + (port) * GPIO_PORT_STRIDE + (offset))
#define GPIO_DATS  0x14
#define GPIO_DATC  0x18
#define GPIO_PES   0x34
#define GPIO_FUNS  0x44
#define GPIO_FUNC  0x48
#define GPIO_SELC  0x58
#define GPIO_DIRS  0x64
#define GPIO_TRGC  0x78

#define LCD_CFG    REG32(0xb3050000)
#define SLCD_CFG   REG32(0xb30500a0)
#define SLCD_CTRL  REG8(0xb30500a4)
#define SLCD_STATE REG8(0xb30500a8)
#define SLCD_DATA  REG32(0xb30500ac)

#define PORT_C 2
#define PORT_E 4
#define PORT_F 5
#define PIN_BACKLIGHT 9
#define PIN_COMMAND_DATA 18
#define PIN_RESET 4
#define PIN_PANEL_POWER 0
#define SLCD_BUSY 1
#define SLCD_COMMAND 0x80000000u

struct panel_register {
    uint16_t reg;
    uint16_t value;
};

static const struct panel_register panel_init[] = {
    {0x0210, 0x003c}, {0x0211, 0x01a3}, {0x0212, 0x0000}, {0x0213, 0x018f},
    {0x0003, 0x0020}, {0x0001, 0x0000}, {0x0002, 0x0100}, {0x0400, 0x80c7},
    {0x0401, 0x0000}, {0x0403, 0x0000}, {0x06f4, 0x0001}, {0x0008, 0x0880},
    {0x0009, 0x8001}, {0x000a, 0x0001}, {0x000d, 0x8000}, {0x0010, 0x0018},
    {0x0021, 0x0323}, {0x0022, 0x0203}, {0x0023, 0x0004}, {0x0100, 0x0030},
    {0x0101, 0x4047}, {0x0102, 0x0193}, {0x0105, 0x0071}, {0x0108, 0x0000},
    {0x0300, 0x0a01}, {0x0301, 0xef19}, {0x0302, 0x1609}, {0x0303, 0x0609},
    {0x0304, 0x0000}, {0x0305, 0x0900}, {0x0306, 0xe916}, {0x0307, 0x190f},
    {0x0308, 0x070a}, {0x0309, 0x0000}, {0x0310, 0x0a01}, {0x0311, 0xef19},
    {0x0312, 0x1609}, {0x0313, 0x0609}, {0x0314, 0x0000}, {0x0315, 0x0900},
    {0x0316, 0xe916}, {0x0317, 0x190f}, {0x0318, 0x070a}, {0x0319, 0x0000},
    {0x0320, 0x0a01}, {0x0321, 0xef19}, {0x0322, 0x1609}, {0x0323, 0x0609},
    {0x0324, 0x0000}, {0x0325, 0x0900}, {0x0326, 0xe916}, {0x0327, 0x190f},
    {0x0328, 0x070a}, {0x0329, 0x0000}, {0x0581, 0x0006}, {0x0583, 0x003f},
    {0x0585, 0x003a}, {0x0589, 0x0090}, {0x0582, 0x0001}, {0x0584, 0x003f},
    {0x0586, 0x003f}, {0x058a, 0x0010}, {0x0587, 0x0001}, {0x0588, 0x001f},
    {0x0590, 0x0000}, {0x0591, 0x0000}, {0x0592, 0x0000}, {0x0593, 0x001d},
    {0x0594, 0x002a}, {0x0595, 0x004d}, {0x0596, 0x007a}, {0x0597, 0x00b1},
    {0x0598, 0x00f2}, {0x05a0, 0x0001}, {0x05a1, 0x00ff}, {0x05a2, 0x0001},
    {0x05a3, 0x0018}, {0x0580, 0x0003}, {0x0606, 0x0000}, {0x010c, 0x1711},
    {0x0111, 0x0001}, {0x0210, 0x003c}, {0x0211, 0x01a3}, {0x0212, 0x0000},
    {0x0213, 0x018f}, {0x0200, 0x01a3}, {0x0201, 0x0000}, {0x0007, 0x0100},
};

static void gpio_output(unsigned port, unsigned pin, int high)
{
    uint32_t mask = 1u << pin;
    GPIO_REG(port, GPIO_FUNC) = mask;
    GPIO_REG(port, GPIO_SELC) = mask;
    GPIO_REG(port, GPIO_DIRS) = mask;
    GPIO_REG(port, GPIO_PES) = mask;
    GPIO_REG(port, high ? GPIO_DATS : GPIO_DATC) = mask;
}

static void gpio_set(unsigned port, unsigned pin, int high)
{
    GPIO_REG(port, high ? GPIO_DATS : GPIO_DATC) = 1u << pin;
}

static void mdelay(unsigned milliseconds)
{
    uint32_t start = OST_COUNT;
    uint32_t ticks = milliseconds * 3000u;
    while ((uint32_t)(OST_COUNT - start) < ticks)
        ;
}

static void slcd_wait(void)
{
    unsigned timeout = 2000000;
    while ((SLCD_STATE & SLCD_BUSY) && --timeout)
        ;
}

static void slcd_command_byte(uint8_t value)
{
    slcd_wait();
    gpio_set(PORT_C, PIN_COMMAND_DATA, 0);
    SLCD_DATA = SLCD_COMMAND | value;
    slcd_wait();
    gpio_set(PORT_C, PIN_COMMAND_DATA, 1);
}

static void slcd_data_byte(uint8_t value)
{
    slcd_wait();
    SLCD_DATA = value;
}

static void panel_write(uint16_t reg, uint16_t value)
{
    slcd_command_byte(reg >> 8);
    slcd_command_byte(reg);
    slcd_data_byte(value >> 8);
    slcd_data_byte(value);
}

static uint16_t test_color(unsigned x, unsigned y)
{
    if (x < 60) return 0xf800;
    if (x < 120) return 0x07e0;
    if (x < 180) return 0x001f;
    if (x < 240) return 0xffff;
    if (x < 300) return 0xffe0;
    if (y < 200) return 0xf81f;
    return 0x07ff;
}

__attribute__((section(".text.start"))) int main(void)
{
    unsigned i, x, y;
    const uint32_t bus_mask = 0x000c30fcu;

    /* Keep the LCD clock conservative and ungate the peripheral. */
    CPM_CLKGR0 |= 1u << 28;
    CPM_LPCDR = (CPM_LPCDR & ~0x7ffu) | 31u;
    CPM_CLKGR0 &= ~(1u << 28);

    GPIO_REG(PORT_C, GPIO_FUNS) = bus_mask;
    GPIO_REG(PORT_C, GPIO_TRGC) = bus_mask;
    GPIO_REG(PORT_C, GPIO_SELC) = bus_mask;
    GPIO_REG(PORT_C, GPIO_PES) = bus_mask;

    gpio_output(PORT_C, PIN_BACKLIGHT, 0);
    gpio_output(PORT_C, PIN_COMMAND_DATA, 1);
    gpio_output(PORT_E, PIN_RESET, 1);
    gpio_output(PORT_F, PIN_PANEL_POWER, 1);

    LCD_CFG = 0x9000008du;
    SLCD_CTRL = 0;
    SLCD_CFG = 0x00001100u;

    mdelay(10);
    gpio_set(PORT_E, PIN_RESET, 0);
    mdelay(10);
    gpio_set(PORT_E, PIN_RESET, 1);
    mdelay(20);

    for (i = 0; i < sizeof(panel_init) / sizeof(panel_init[0]); ++i) {
        panel_write(panel_init[i].reg, panel_init[i].value);
        if (i == 10 || i == 26 || i == 31 || i == 57)
            mdelay(100);
        else if (i == 72 || i == 80 || i == 86 || i == 87)
            mdelay(200);
    }

    slcd_command_byte(0x02);
    slcd_command_byte(0x02);
    mdelay(200);
    SLCD_CFG = 0x00000d00u;

    for (y = 0; y < 400; ++y) {
        for (x = 0; x < 360; ++x) {
            slcd_wait();
            SLCD_DATA = test_color(x, y);
        }
    }

    slcd_wait();
    gpio_set(PORT_C, PIN_BACKLIGHT, 1);
    return 0;
}
