typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;

#define REG8(a)  (*(volatile uint8_t *)(a))
#define REG16(a) (*(volatile uint16_t *)(a))
#define REG32(a) (*(volatile uint32_t *)(a))

#define CPM_CLKGR0 REG32(0xb0000020)
#define GPIO_E(offset) REG32(0xb0010400 + (offset))
#define I2C_BASE 0xb0051000
#define I2C_CTRL REG8(I2C_BASE + 0x00)
#define I2C_TAR REG16(I2C_BASE + 0x04)
#define I2C_DC REG16(I2C_BASE + 0x10)
#define I2C_SHCNT REG16(I2C_BASE + 0x14)
#define I2C_SLCNT REG16(I2C_BASE + 0x18)
#define I2C_INTST REG16(I2C_BASE + 0x2c)
#define I2C_INTM REG16(I2C_BASE + 0x30)
#define I2C_TXTL REG8(I2C_BASE + 0x3c)
#define I2C_CINTR REG8(I2C_BASE + 0x40)
#define I2C_CTXABRT REG8(I2C_BASE + 0x54)
#define I2C_ENB REG8(I2C_BASE + 0x6c)
#define I2C_STA REG8(I2C_BASE + 0x70)
#define I2C_TXABRT REG16(I2C_BASE + 0x80)
#define I2C_ENSTA REG8(I2C_BASE + 0x9c)

#define RESULT ((volatile uint8_t *)0xf4003e00)
#define STATUS ((volatile uint32_t *)0xf4003f00)

static int wait_mask8(volatile uint8_t *reg, uint8_t mask, uint8_t value)
{
    unsigned timeout = 1000000;
    while (((*reg) & mask) != value && --timeout)
        ;
    return timeout != 0;
}

static void i2c_init(void)
{
    const uint32_t pins = 0xc0000000u;
    GPIO_E(0x44) = pins;
    GPIO_E(0x78) = pins;
    GPIO_E(0x58) = pins;
    GPIO_E(0x34) = pins;
    CPM_CLKGR0 &= ~(1u << 6);

    I2C_ENB = 0;
    wait_mask8((volatile uint8_t *)(I2C_BASE + 0x9c), 1, 0);
    I2C_CTRL = 0x63;
    I2C_SHCNT = 600;
    I2C_SLCNT = 620;
    I2C_TAR = 0x34;
    I2C_INTM = 0;
    I2C_TXTL = 1;
    I2C_ENB = 1;
    wait_mask8((volatile uint8_t *)(I2C_BASE + 0x9c), 1, 1);
}

static int axp_read(uint8_t reg, uint8_t *value)
{
    unsigned timeout;
    (void)I2C_CINTR;
    (void)I2C_CTXABRT;
    I2C_DC = reg;
    I2C_DC = 0x100;

    timeout = 1000000;
    while (!(I2C_STA & (1 << 3)) && --timeout) {
        if ((I2C_INTST & (1 << 6)) || I2C_TXABRT)
            return -1;
    }
    if (!timeout)
        return -2;
    *value = I2C_DC;

    timeout = 1000000;
    while ((I2C_STA & (1 << 5)) && --timeout)
        ;
    return timeout ? 0 : -3;
}

__attribute__((section(".text.start"))) int main(void)
{
    unsigned reg;
    uint8_t value;
    uint32_t errors = 0;

    i2c_init();
    for (reg = 0; reg < 256; ++reg) {
        if (axp_read(reg, &value) == 0)
            RESULT[reg] = value;
        else {
            RESULT[reg] = 0xee;
            ++errors;
            i2c_init();
        }
    }
    STATUS[0] = 0x41585031;
    STATUS[1] = errors;
    STATUS[2] = I2C_TXABRT;
    STATUS[3] = I2C_STA;
    STATUS[4] = RESULT[0x12];
    STATUS[5] = 0x52454144; /* "READ": this probe performs no PMU writes. */
    return 0;
}
