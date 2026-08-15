typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;

#define REG8(a)  (*(volatile uint8_t *)(a))
#define REG16(a) (*(volatile uint16_t *)(a))
#define REG32(a) (*(volatile uint32_t *)(a))

#define CPM_CPCCR REG32(0xb0000000)
#define CPM_CLKGR0 REG32(0xb0000020)
#define CPM_LPCDR REG32(0xb0000064)
#define GPIO_BASE 0xb0010000
#define GPIO_STRIDE 0x100
#define GPIO_REG(port, offset) REG32(GPIO_BASE + (port) * GPIO_STRIDE + (offset))
#define GPIO_PIN  0x00
#define GPIO_DAT  0x10
#define GPIO_DATS 0x14
#define GPIO_DATC 0x18
#define GPIO_FUN  0x40
#define GPIO_FUNS 0x44
#define GPIO_FUNC 0x48
#define GPIO_SEL  0x50
#define GPIO_SELC 0x58
#define GPIO_DIR  0x60
#define GPIO_DIRS 0x64
#define GPIO_TRG  0x70
#define GPIO_TRGC 0x78
#define GPIO_PES  0x34

#define LCD_CFG REG32(0xb3050000)
#define LCD_CTRL REG32(0xb3050030)
#define LCD_STATE REG32(0xb3050034)
#define SLCD_CFG REG32(0xb30500a0)
#define SLCD_CTRL REG8(0xb30500a4)
#define SLCD_STATE REG8(0xb30500a8)
#define SLCD_DATA REG32(0xb30500ac)

#define PORT_C 2
#define PORT_E 4
#define PORT_F 5
#define PIN_CHIP_SELECT 9
#define PIN_COMMAND_DATA 18
#define PIN_RESET 4
#define PIN_BACKLIGHT 1
#define PIN_PANEL_POWER 0
#define LCD_BUS_MASK 0x000c30fcu
#define SLCD_BUSY 1u
#define SLCD_COMMAND 0x80000000u
#define TRACE ((volatile uint32_t *)0xa3f01000)

struct panel_register {
    uint16_t reg;
    uint16_t value;
    uint16_t delay_us;
};

static const struct panel_register panel_init[] = {
    {0x0003, 0x0020,   0}, {0x0001, 0x0000,   0},
    {0x0002, 0x0100,   0}, {0x0400, 0x80c7,   0},
    {0x0401, 0x0000,   0}, {0x0403, 0x0000,   0},
    {0x06f4, 0x0001, 100}, {0x0008, 0x0880,   0},
    {0x0009, 0x8001,   0}, {0x000a, 0x0001,   0},
    {0x000d, 0x8000,   0}, {0x0010, 0x0018,   0},
    {0x0021, 0x0323,   0}, {0x0022, 0x0203,   0},
    {0x0023, 0x0004,   0}, {0x0100, 0x0030,   0},
    {0x0101, 0x4047,   0}, {0x0102, 0x0193,   0},
    {0x0105, 0x0071,   0}, {0x0108, 0x0000,   0},
    {0x0300, 0x0a01,   0}, {0x0301, 0xef19,   0},
    {0x0302, 0x1609, 100}, {0x0303, 0x0609,   0},
    {0x0304, 0x0000,   0}, {0x0305, 0x0900,   0},
    {0x0306, 0xe916,   0}, {0x0307, 0x190f,   0},
    {0x0308, 0x070a,   0}, {0x0309, 0x0000,   0},
    {0x0310, 0x0a01,   0}, {0x0311, 0xef19,   0},
    {0x0312, 0x1609,   0}, {0x0313, 0x0609,   0},
    {0x0314, 0x0000,   0}, {0x0315, 0x0900,   0},
    {0x0316, 0xe916,   0}, {0x0317, 0x190f, 100},
    {0x0318, 0x070a,   0}, {0x0319, 0x0000,   0},
    {0x0320, 0x0a01,   0}, {0x0321, 0xef19,   0},
    {0x0322, 0x1609,   0}, {0x0323, 0x0609,   0},
    {0x0324, 0x0000,   0}, {0x0325, 0x0900,   0},
    {0x0326, 0xe916,   0}, {0x0327, 0x190f,   0},
    {0x0328, 0x070a,   0}, {0x0329, 0x0000,   0},
    {0x0581, 0x0006,   0}, {0x0583, 0x003f,   0},
    {0x0585, 0x003a,   0}, {0x0589, 0x0090, 100},
    {0x0582, 0x0001,   0}, {0x0584, 0x003f,   0},
    {0x0586, 0x003f,   0}, {0x058a, 0x0010,   0},
    {0x0587, 0x0001,   0}, {0x0588, 0x001f,   0},
    {0x0590, 0x0000,   0}, {0x0591, 0x0000,   0},
    {0x0592, 0x0000,   0}, {0x0593, 0x001d,   0},
    {0x0594, 0x002a,   0}, {0x0595, 0x004d,   0},
    {0x0596, 0x007a,   0}, {0x0597, 0x00b1,   0},
    {0x0598, 0x00f2, 200}, {0x05a0, 0x0001,   0},
    {0x05a1, 0x00ff,   0}, {0x05a2, 0x0001,   0},
    {0x05a3, 0x0018,   0}, {0x0580, 0x0003,   0},
    {0x0606, 0x0000,   0}, {0x010c, 0x1711,   0},
    {0x0111, 0x0001, 200}, {0x0210, 0x003c,   0},
    {0x0211, 0x01a3,   0}, {0x0212, 0x0000,   0},
    {0x0213, 0x018f,   0}, {0x0200, 0x01a3,   0},
    {0x0201, 0x0000, 200}, {0x0007, 0x0100, 200},
};

static uint32_t cp0_count(void)
{
    uint32_t value;
    __asm__ volatile("mfc0 %0, $9" : "=r"(value));
    return value;
}

static void delay_ticks(uint32_t ticks)
{
    uint32_t start = cp0_count();
    while ((uint32_t)(cp0_count() - start) < ticks)
        ;
}

static void udelay(unsigned us)
{
    delay_ticks(us * 240u);
}

static void mdelay(unsigned ms)
{
    delay_ticks(ms * 240000u);
}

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

static int slcd_wait(void)
{
    unsigned timeout = 1000000;
    while ((SLCD_STATE & SLCD_BUSY) && --timeout)
        ;
    return timeout != 0;
}

static int command_byte(uint8_t value)
{
    if (!slcd_wait()) return 0;
    gpio_set(PORT_C, PIN_COMMAND_DATA, 0);
    udelay(1);
    SLCD_DATA = SLCD_COMMAND | value;
    udelay(1);
    if (!slcd_wait()) return 0;
    gpio_set(PORT_C, PIN_COMMAND_DATA, 1);
    return 1;
}

static int data_byte(uint8_t value)
{
    if (!slcd_wait()) return 0;
    udelay(1);
    SLCD_DATA = value;
    udelay(1);
    return slcd_wait();
}

static int panel_command(uint16_t command)
{
    return command_byte(command >> 8) && command_byte(command);
}

static int panel_write(uint16_t reg, uint16_t value)
{
    return panel_command(reg) && data_byte(value >> 8) && data_byte(value);
}

static void save_state(unsigned stage, unsigned result)
{
    TRACE[0] = 0x31505358u; /* "XSP1" */
    TRACE[1] = stage;
    TRACE[2] = result;
    TRACE[3] = CPM_CPCCR;
    TRACE[4] = CPM_CLKGR0;
    TRACE[5] = CPM_LPCDR;
    TRACE[6] = LCD_CFG;
    TRACE[7] = LCD_CTRL;
    TRACE[8] = LCD_STATE;
    TRACE[9] = SLCD_CFG;
    TRACE[10] = SLCD_CTRL;
    TRACE[11] = SLCD_STATE;
    TRACE[12] = GPIO_REG(PORT_C, GPIO_PIN);
    TRACE[13] = GPIO_REG(PORT_C, GPIO_FUN);
    TRACE[14] = GPIO_REG(PORT_C, GPIO_SEL);
    TRACE[15] = GPIO_REG(PORT_C, GPIO_DIR);
    TRACE[16] = GPIO_REG(PORT_E, GPIO_PIN);
    TRACE[17] = GPIO_REG(PORT_E, GPIO_DAT);
    TRACE[18] = GPIO_REG(PORT_F, GPIO_PIN);
    TRACE[19] = GPIO_REG(PORT_F, GPIO_DAT);
    __asm__ volatile("sync" ::: "memory");
}

static int set_window(void)
{
    SLCD_CFG = 0x00001100;
    return panel_write(0x0210, 180) && panel_write(0x0211, 299) &&
           panel_write(0x0212, 140) && panel_write(0x0213, 259) &&
           panel_write(0x0200, 299) && panel_write(0x0201, 140) &&
           panel_command(0x0202);
}

__attribute__((section(".text.start"))) int main(void)
{
    unsigned i;

    save_state(0, 0);

    CPM_CLKGR0 |= 1u << 28;
    LCD_CTRL = 0x20000005u;
    LCD_CFG = 0x9000008du;
    SLCD_CTRL = 0;
    SLCD_CFG = 0x00001100u;
    CPM_LPCDR = 0x0000000du;
    CPM_CPCCR |= 1u << 22;
    CPM_CLKGR0 &= ~(1u << 28);
    LCD_CTRL |= 1u << 3;
    save_state(1, 1);

    gpio_output(PORT_F, PIN_PANEL_POWER, 1);
    mdelay(5);
    GPIO_REG(PORT_C, GPIO_FUNS) = LCD_BUS_MASK;
    GPIO_REG(PORT_C, GPIO_TRGC) = LCD_BUS_MASK;
    GPIO_REG(PORT_C, GPIO_SELC) = LCD_BUS_MASK;
    GPIO_REG(PORT_C, GPIO_PES) = LCD_BUS_MASK;
    gpio_output(PORT_C, PIN_CHIP_SELECT, 1);
    gpio_output(PORT_E, PIN_RESET, 1);
    mdelay(10);
    gpio_set(PORT_E, PIN_RESET, 0);
    mdelay(10);
    gpio_set(PORT_E, PIN_RESET, 1);
    mdelay(20);
    gpio_output(PORT_C, PIN_COMMAND_DATA, 1);
    gpio_set(PORT_C, PIN_CHIP_SELECT, 0);
    save_state(2, 1);

    for (i = 0; i < sizeof(panel_init) / sizeof(panel_init[0]); ++i) {
        if (!panel_write(panel_init[i].reg, panel_init[i].value)) {
            save_state(3, 0x10000u | i);
            return 1;
        }
        if (panel_init[i].delay_us)
            udelay(panel_init[i].delay_us);
    }
    save_state(3, 1);

    if (!set_window()) {
        save_state(4, 0x20000u);
        return 2;
    }
    udelay(200);
    SLCD_CFG = 0x00000d00u;
    for (i = 0; i < 120u * 120u; ++i) {
        uint16_t color = i % 120 < 40 ? 0xf800 :
                         (i % 120 < 80 ? 0x07e0 : 0x001f);
        if (!slcd_wait()) {
            save_state(4, 0x30000u | i);
            return 3;
        }
        SLCD_DATA = color;
    }
    if (!slcd_wait()) {
        save_state(4, 0x40000u);
        return 4;
    }
    save_state(4, 1);

    gpio_output(PORT_E, PIN_BACKLIGHT, 1);
    save_state(5, 1);
    save_state(6, 1);
    return 0;
}
