/***************************************************************************
 * R61509-family LCD support for the first-generation FiiO X5.
 *
 * The panel sequence and GPIO order below are transcribed from the stock 2.6
 * firmware. Updates intentionally use bounded PIO while the port is brought
 * up; LCD DMA can replace this once orientation and color order are verified.
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY
 * KIND, either express or implied.
 ****************************************************************************/

#include "config.h"
#include "backlight-target.h"
#include "cpu.h"
#include "kernel.h"
#include "lcd.h"
#include <string.h>

#define LCD_BUS_MASK           0x000c30fcu
#define LCD_DATA_MASK          0x000030fcu
#define LCD_CHIP_SELECT        (32 * 2 + 9)
#define LCD_COMMAND_DATA       (32 * 2 + 18)
#define LCD_WRITE_STROBE       (32 * 2 + 19)
#define LCD_RESET              (32 * 4 + 4)
#define LCD_PANEL_POWER        (32 * 5 + 0)

#define LCD_PHYSICAL_X_OFFSET  60
#define LCD_CFG_STOCK          0x9000008du
#define LCD_CTRL_STOCK         0x20000005u
#define SLCD_CFG_STOCK         0x00001100u
#define LCD_CLOCK_DIVIDER      0x0000000du
#define LCD_PROBE_CLOCK_DIVIDER 0x000007ffu
#define SLCD_COMMAND           0x80000000u
#define SLCD_WAIT_LIMIT        8192u
#define SLCD_FRAME_WAIT_BUDGET 262144u
#define SLCD_PROBE_SAMPLE_LIMIT 100000u
#define LCD_PROBE_BUSY_SEEN    (1u << 31)
#define LCD_PROBE_TIMEOUT      (1u << 30)
#define LCD_DAMAGE_TILE_WIDTH  20
#define LCD_DAMAGE_TILE_HEIGHT 20
#define LCD_DAMAGE_COLS        ((LCD_WIDTH + LCD_DAMAGE_TILE_WIDTH - 1) / \
                                LCD_DAMAGE_TILE_WIDTH)
#define LCD_DAMAGE_ROWS        ((LCD_HEIGHT + LCD_DAMAGE_TILE_HEIGHT - 1) / \
                                LCD_DAMAGE_TILE_HEIGHT)
#define LCD_FRAME_PIXELS       (LCD_WIDTH * LCD_HEIGHT)
#define LCD_VALID_BYTES        ((LCD_FRAME_PIXELS + 7) / 8)

#ifdef FIIO_X5_LCD_TRACE_RETURN
#define X5_LCD_TRACE_WORDS     ((volatile uint32_t *)0xa3f01000)
#define X5_LCD_TRACE_MAGIC     0x31444c58u /* "XLD1" */
#define X5_LCD_TRACE_RECORD_WORDS 40
#define X5_LCD_TRACE_RECORDS   10
#endif

struct panel_register
{
    unsigned short reg;
    unsigned short value;
    unsigned short delay_us;
};

typedef void *(*lcd_fbaddr_fn)(int x, int y);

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

static bool lcd_ready;
static struct mutex lcd_mutex;
static volatile uint32_t lcd_bus_probe;
static fb_data lcd_shadow[LCD_FRAME_PIXELS];
static unsigned char lcd_shadow_valid[LCD_VALID_BYTES];
static uint64_t lcd_perf_requests;
static uint64_t lcd_perf_unchanged;
static uint64_t lcd_perf_presented;
static uint64_t lcd_perf_failed;
static uint64_t lcd_perf_flush_completed;
static uint64_t lcd_perf_presented_pixels;
static uint64_t lcd_perf_sample_requests;
static uint64_t lcd_perf_sample_unchanged;
static uint64_t lcd_perf_sample_presented;
static uint64_t lcd_perf_sample_failed;
static uint64_t lcd_perf_sample_flushes;
static uint64_t lcd_perf_sample_pixels;
static long lcd_perf_sample_tick;
static uint32_t lcd_perf_rates[6];
extern struct frame_buffer_t lcd_framebuffer_default;
#ifdef FIIO_X5_LCD_HYBRID_PIO
static bool lcd_fast_pio_ready;
static volatile uint32_t lcd_update_count;
static volatile uint32_t lcd_fast_update_count;
static volatile uint32_t lcd_fast_failure_count;
static volatile uint32_t lcd_debug_phase;
#endif
#ifdef FIIO_X5_LCD_LIVE_DIAGNOSTIC
static volatile uint32_t lcd_diag_step;
static volatile uint32_t lcd_diag_result;

#ifdef FIIO_X5_LCD_TRACE_RETURN
static void lcd_trace_init(void)
{
    X5_LCD_TRACE_WORDS[0] = X5_LCD_TRACE_MAGIC;
    X5_LCD_TRACE_WORDS[1] = 0;
    asm volatile("sync" ::: "memory");
}

static void lcd_trace_capture(unsigned int step)
{
    volatile uint32_t *record;
    uint32_t backlight[5];
    unsigned int index = X5_LCD_TRACE_WORDS[1];

    if (index >= X5_LCD_TRACE_RECORDS)
        return;

    record = &X5_LCD_TRACE_WORDS[2 + index * X5_LCD_TRACE_RECORD_WORDS];
    record[0] = step;
    record[1] = lcd_diag_result;
    record[2] = lcd_ready;
    record[3] = lcd_bus_probe;
    record[4] = REG_CPM_CPCCR;
    record[5] = REG_CPM_CLKGR0;
    record[6] = REG_CPM_LPCDR;
    record[7] = REG_LCD_CFG;
    record[8] = REG_LCD_CTRL;
    record[9] = REG_LCD_STATE;
    record[10] = REG_SLCD_CFG;
    record[11] = REG_SLCD_CTRL;
    record[12] = REG_SLCD_STATE;
    record[13] = REG_GPIO_PXPIN(2);
    record[14] = REG_GPIO_PXDAT(2);
    record[15] = REG_GPIO_PXFUN(2);
    record[16] = REG_GPIO_PXSEL(2);
    record[17] = REG_GPIO_PXDIR(2);
    record[18] = REG_GPIO_PXTRG(2);
    record[19] = REG_GPIO_PXPIN(4);
    record[20] = REG_GPIO_PXDAT(4);
    record[21] = REG_GPIO_PXFUN(4);
    record[22] = REG_GPIO_PXSEL(4);
    record[23] = REG_GPIO_PXDIR(4);
    record[24] = REG_GPIO_PXTRG(4);
    record[25] = REG_GPIO_PXPIN(5);
    record[26] = REG_GPIO_PXDAT(5);
    record[27] = REG_GPIO_PXFUN(5);
    record[28] = REG_GPIO_PXSEL(5);
    record[29] = REG_GPIO_PXDIR(5);
    record[30] = REG_GPIO_PXTRG(5);
    record[31] = REG_TCU_TER;
    record[32] = REG_TCU_TSR;
    record[33] = ((uint32_t)REG_TCU_TCSR(1) << 16) | REG_TCU_TCNT(1);
    record[34] = ((uint32_t)REG_TCU_TDHR(1) << 16) | REG_TCU_TDFR(1);
    fiiox5_backlight_diag_state(backlight);
    for (unsigned int i = 0; i < ARRAYLEN(backlight); ++i)
        record[35 + i] = backlight[i];

    asm volatile("sync" ::: "memory");
    X5_LCD_TRACE_WORDS[1] = index + 1;
    asm volatile("sync" ::: "memory");
}
#endif

void fiiox5_lcd_diag_state(uint32_t *state)
{
    state[0] = lcd_diag_step;
    state[1] = lcd_diag_result;
    state[2] = lcd_ready;
    state[3] = lcd_bus_probe;
}
#else
void fiiox5_lcd_diag_state(uint32_t *state)
{
    state[0] = 0;
    state[1] = 0;
    state[2] = lcd_ready;
    state[3] = lcd_bus_probe;
}
#endif
static void lcd_controller_init_pio(void);
static bool slcd_wait(void);
static void slcd_probe_bus(void);
static void slcd_command_mode(void);
static void slcd_pixel_mode(void);
#ifdef FIIO_X5_LCD_HYBRID_PIO
static bool slcd_pixel_bus_begin(void);
static bool slcd_pixel_bus_end(void);
#endif
static bool panel_command(unsigned short command);
static bool panel_write(unsigned short reg, unsigned short value);
static bool panel_write_test_strip(void);

#ifdef FIIO_X5_LCD_GPIO_BITBANG
static void gpio_bus_init(void)
{
    REG_GPIO_PXFUNC(2) = LCD_BUS_MASK;
    REG_GPIO_PXTRGC(2) = LCD_BUS_MASK;
    REG_GPIO_PXSELC(2) = LCD_BUS_MASK;
    REG_GPIO_PXDIRS(2) = LCD_BUS_MASK;
    REG_GPIO_PXPES(2) = LCD_BUS_MASK;

    __gpio_set_pin(LCD_COMMAND_DATA);
    __gpio_set_pin(LCD_WRITE_STROBE);
}

static uint32_t gpio_map_data(unsigned int value)
{
    return ((value & 0x3fu) << 2) | ((value & 0xc0u) << 6);
}

static void gpio_bus_delay(void)
{
    unsigned int i;

    for (i = 0; i < 40; ++i)
        asm volatile("nop");
}

static void gpio_bus_byte(unsigned int value, bool data)
{
    REG_GPIO_PXDATC(2) = LCD_DATA_MASK;
    REG_GPIO_PXDATS(2) = gpio_map_data(value);

    if (data)
        __gpio_set_pin(LCD_COMMAND_DATA);
    else
        __gpio_clear_pin(LCD_COMMAND_DATA);

    __gpio_clear_pin(LCD_WRITE_STROBE);
    gpio_bus_delay();
    __gpio_set_pin(LCD_WRITE_STROBE);
    gpio_bus_delay();
}

static void gpio_data16(unsigned short value)
{
    gpio_bus_byte(value >> 8, true);
    gpio_bus_byte(value, true);
}
#endif

#ifdef FIIO_X5_LCD_LIVE_DIAGNOSTIC
void fiiox5_lcd_diag_step(unsigned int step)
{
    lcd_diag_step = step;
    lcd_diag_result = step << 24;

    switch (step)
    {
        case 1:
            lcd_controller_init_pio();
            lcd_diag_result |= 1;
            break;

        case 2:
            __gpio_as_output(LCD_PANEL_POWER);
            __gpio_set_pin(LCD_PANEL_POWER);
            mdelay(5);
            lcd_diag_result |= 1;
            break;

        case 3:
            REG_GPIO_PXFUNS(2) = LCD_BUS_MASK;
            REG_GPIO_PXTRGC(2) = LCD_BUS_MASK;
            REG_GPIO_PXSELC(2) = LCD_BUS_MASK;
            REG_GPIO_PXPES(2) = LCD_BUS_MASK;
            lcd_diag_result |= 1;
            break;

        case 4:
            __gpio_as_output(LCD_CHIP_SELECT);
            __gpio_set_pin(LCD_CHIP_SELECT);
            slcd_probe_bus();
            lcd_diag_result |= 1;
            break;

        case 5:
            __gpio_as_output(LCD_RESET);
            __gpio_set_pin(LCD_RESET);
            mdelay(10);
            __gpio_clear_pin(LCD_RESET);
            mdelay(10);
            __gpio_set_pin(LCD_RESET);
            mdelay(20);
            lcd_diag_result |= 1;
            break;

        case 6:
            __gpio_as_output(LCD_COMMAND_DATA);
            __gpio_set_pin(LCD_COMMAND_DATA);
            __gpio_clear_pin(LCD_CHIP_SELECT);
            slcd_command_mode();
            lcd_diag_result |= 1;
            break;

        case 7:
        {
            unsigned int i;

            lcd_ready = false;
            for (i = 0; i < ARRAYLEN(panel_init); ++i)
            {
                if (!panel_write(panel_init[i].reg, panel_init[i].value))
                {
                    lcd_diag_result = 0x70010000 | i;
#ifdef FIIO_X5_LCD_TRACE_RETURN
                    lcd_trace_capture(step);
#endif
                    return;
                }

                if (panel_init[i].delay_us)
                    udelay(panel_init[i].delay_us);
            }

            if (!panel_command(0x0202))
            {
                lcd_diag_result = 0x70020000;
#ifdef FIIO_X5_LCD_TRACE_RETURN
                lcd_trace_capture(step);
#endif
                return;
            }

            udelay(200);
            slcd_pixel_mode();
            lcd_ready = slcd_wait();
            lcd_diag_result = lcd_ready ? 0x70000001 : 0x70030000;
            break;
        }

        case 8:
            if (lcd_ready)
                lcd_ready = panel_write_test_strip();
            lcd_diag_result = lcd_ready ? 0x80000001 : 0x80010000;
            break;

        case 9:
            (void)backlight_hw_init();
            backlight_hw_on();
            lcd_diag_result = 0x90000001;
            break;

        case 10:
            backlight_hw_static_test();
            lcd_diag_result = 0xa0000001;
            break;
    }

#ifdef FIIO_X5_LCD_TRACE_RETURN
    lcd_trace_capture(step);
#endif
}
#endif

static void lcd_controller_init_pio(void)
{
    __cpm_stop_lcd();
    REG_LCD_CTRL = LCD_CTRL_STOCK;
    REG_LCD_CFG = LCD_CFG_STOCK;
    REG_SLCD_CTRL = 0;
    REG_SLCD_CFG = SLCD_CFG_STOCK;
    REG_CPM_LPCDR = LCD_CLOCK_DIVIDER;
    REG_CPM_CPCCR |= CPCCR_CE;
    __cpm_start_lcd();
#if defined(FIIO_X5_LCD_ENA_ONLY) || defined(FIIO_X5_LCD_TRACE_RETURN)
    REG_LCD_CTRL |= LCD_CTRL_ENA;
#endif
}

static bool slcd_wait(void)
{
    unsigned int timeout = SLCD_WAIT_LIMIT;

    while ((REG_SLCD_STATE & SLCD_STATE_BUSY) && --timeout)
        ;

    return timeout != 0;
}

#ifdef FIIO_X5_LCD_HYBRID_PIO
static bool slcd_wait_budget(unsigned int *budget)
{
    while (REG_SLCD_STATE & SLCD_STATE_BUSY)
    {
        if (*budget == 0)
            return false;
        --*budget;
    }

    return true;
}
#endif

static bool slcd_probe_byte(unsigned int value, uint32_t *last_pin,
                            uint32_t *transitions, bool *busy_seen)
{
    unsigned int i;
    bool saw_busy = false;

    REG_SLCD_DATA = SLCD_COMMAND | (value & 0xff);
    for (i = 0; i < SLCD_PROBE_SAMPLE_LIMIT; ++i)
    {
        uint32_t state = REG_SLCD_STATE;
        uint32_t pin = REG_GPIO_PXPIN(2);

        *transitions |= (*last_pin ^ pin) & LCD_BUS_MASK;
        *last_pin = pin;
        if (state & SLCD_STATE_BUSY)
        {
            saw_busy = true;
            *busy_seen = true;
        }
        else if (saw_busy || i >= 32)
        {
            return true;
        }
    }

    return false;
}

static void slcd_probe_bus(void)
{
    uint32_t last_pin = REG_GPIO_PXPIN(2);
    uint32_t transitions = 0;
    bool busy_seen = false;
    bool complete;

    /* PC9 is high, so these slow writes cannot reach the panel. Slowing the
     * peripheral makes BUSY and pad transitions observable by software. */
    REG_CPM_LPCDR = LCD_PROBE_CLOCK_DIVIDER;
    REG_CPM_CPCCR |= CPCCR_CE;
    udelay(10);

    complete = slcd_probe_byte(0x55, &last_pin, &transitions, &busy_seen);
    complete &= slcd_probe_byte(0xaa, &last_pin, &transitions, &busy_seen);

    REG_CPM_LPCDR = LCD_CLOCK_DIVIDER;
    REG_CPM_CPCCR |= CPCCR_CE;
    udelay(10);

    lcd_bus_probe = (transitions & LCD_BUS_MASK) | (2u << 20);
    if (busy_seen)
        lcd_bus_probe |= LCD_PROBE_BUSY_SEEN;
    if (!complete)
        lcd_bus_probe |= LCD_PROBE_TIMEOUT;
}

static void slcd_command_mode(void)
{
    REG_SLCD_CFG = (REG_SLCD_CFG & ~SLCD_CFG_DWIDTH_MASK) |
                   SLCD_CFG_DWIDTH_8BIT_x1;
}

static void slcd_pixel_mode(void)
{
    REG_SLCD_CFG = (REG_SLCD_CFG & ~SLCD_CFG_DWIDTH_MASK) |
                   SLCD_CFG_DWIDTH_8BIT_x2;
}

#ifdef FIIO_X5_LCD_HYBRID_PIO
static bool slcd_pixel_bus_begin(void)
{
    if (!slcd_wait())
        return false;

    /* Give only the data pins and write strobe to the SLCD peripheral. PC18
     * remains a GPIO because the X5 board drives command/data separately. */
    REG_GPIO_PXFUNS(2) = LCD_DATA_MASK | (1u << 19);
    REG_GPIO_PXTRGC(2) = LCD_DATA_MASK | (1u << 19);
    REG_GPIO_PXSELC(2) = LCD_DATA_MASK | (1u << 19);
    REG_GPIO_PXPES(2) = LCD_DATA_MASK | (1u << 19);
    __gpio_as_output(LCD_COMMAND_DATA);
    __gpio_set_pin(LCD_COMMAND_DATA);
    slcd_pixel_mode();
    return true;
}

static bool slcd_pixel_bus_end(void)
{
    bool complete = slcd_wait();

    gpio_bus_init();
    return complete;
}

void fiiox5_lcd_enable_fast_pio(void)
{
    mutex_lock(&lcd_mutex);
    lcd_debug_phase = 0x100;
    lcd_controller_init_pio();
    lcd_fast_pio_ready = true;
    lcd_debug_phase = 0x101;
    mutex_unlock(&lcd_mutex);
}

void fiiox5_lcd_disable_fast_pio(void)
{
    lcd_fast_pio_ready = false;
    lcd_debug_phase = 0x1ff;
}

void fiiox5_lcd_debug_state(uint32_t *state)
{
    state[0] = lcd_ready;
    state[1] = lcd_fast_pio_ready;
    state[2] = lcd_update_count;
    state[3] = lcd_fast_update_count;
    state[4] = lcd_fast_failure_count;
    state[5] = lcd_debug_phase;
}

void fiiox5_lcd_perf_state(uint32_t *state)
{
    long now;
    unsigned long elapsed;

    mutex_lock(&lcd_mutex);
    now = current_tick;
    elapsed = now - lcd_perf_sample_tick;
    if (lcd_perf_sample_tick == 0 || elapsed >= HZ)
    {
        if (lcd_perf_sample_tick != 0 && elapsed != 0)
        {
            lcd_perf_rates[0] =
                (lcd_perf_requests - lcd_perf_sample_requests) * HZ / elapsed;
            lcd_perf_rates[1] =
                (lcd_perf_presented - lcd_perf_sample_presented) * HZ / elapsed;
            lcd_perf_rates[2] =
                (lcd_perf_flush_completed - lcd_perf_sample_flushes) * HZ /
                elapsed;
            lcd_perf_rates[3] =
                ((lcd_perf_presented_pixels - lcd_perf_sample_pixels) * HZ /
                 elapsed) / 1000;
            lcd_perf_rates[4] =
                (lcd_perf_unchanged - lcd_perf_sample_unchanged) * HZ /
                elapsed;
            lcd_perf_rates[5] =
                (lcd_perf_failed - lcd_perf_sample_failed) * HZ / elapsed;
        }
        lcd_perf_sample_tick = now;
        lcd_perf_sample_requests = lcd_perf_requests;
        lcd_perf_sample_presented = lcd_perf_presented;
        lcd_perf_sample_flushes = lcd_perf_flush_completed;
        lcd_perf_sample_pixels = lcd_perf_presented_pixels;
        lcd_perf_sample_unchanged = lcd_perf_unchanged;
        lcd_perf_sample_failed = lcd_perf_failed;
    }
    for (unsigned int i = 0; i < ARRAYLEN(lcd_perf_rates); ++i)
        state[i] = lcd_perf_rates[i];
    state[6] = lcd_fast_pio_ready;
    state[7] = lcd_fast_failure_count;
    mutex_unlock(&lcd_mutex);
}
#endif

static bool slcd_command_byte(unsigned int value)
{
    if (!slcd_wait())
        return false;

    __gpio_clear_pin(LCD_COMMAND_DATA);
    udelay(1);
    REG_SLCD_DATA = SLCD_COMMAND | (value & 0xff);
    udelay(1);

    if (!slcd_wait())
        return false;

    __gpio_set_pin(LCD_COMMAND_DATA);
    return true;
}

static bool slcd_data_byte(unsigned int value)
{
    if (!slcd_wait())
        return false;

    udelay(1);
    REG_SLCD_DATA = value & 0xff;
    udelay(1);
    return slcd_wait();
}

static bool panel_command(unsigned short command)
{
#ifdef FIIO_X5_LCD_GPIO_BITBANG
    gpio_bus_byte(command >> 8, false);
    gpio_bus_byte(command, false);
    return true;
#else
    return slcd_command_byte(command >> 8) &&
           slcd_command_byte(command);
#endif
}

static bool panel_write(unsigned short reg, unsigned short value)
{
#ifdef FIIO_X5_LCD_GPIO_BITBANG
    panel_command(reg);
    gpio_data16(value);
    return true;
#else
    return panel_command(reg) &&
           slcd_data_byte(value >> 8) &&
           slcd_data_byte(value);
#endif
}

static bool panel_set_window(int x, int y, int width, int height)
{
    /* Stock maps the 400x360 framebuffer into the 360x400 panel window as
     * (logical_x, logical_y) -> (419 - logical_y, logical_x). Register 0x0003
     * makes GRAM advance down the physical Y axis, then left on X. */
    unsigned short left = LCD_PHYSICAL_X_OFFSET + LCD_HEIGHT - y - height;
    unsigned short right = LCD_PHYSICAL_X_OFFSET + LCD_HEIGHT - y - 1;
    unsigned short top = x;
    unsigned short bottom = x + width - 1;

#ifndef FIIO_X5_LCD_GPIO_BITBANG
    slcd_command_mode();
#endif
    return panel_write(0x0210, left) &&
           panel_write(0x0211, right) &&
           panel_write(0x0212, top) &&
           panel_write(0x0213, bottom) &&
           panel_write(0x0200, right) &&
           panel_write(0x0201, top) &&
           panel_command(0x0202);
}

static bool panel_write_test_strip(void)
{
    unsigned int i;

    if (!panel_set_window(0, 0, 400, 16))
        return false;

    udelay(200);
#ifndef FIIO_X5_LCD_GPIO_BITBANG
    slcd_pixel_mode();
#endif
    for (i = 0; i < 16 * 400; ++i)
    {
#ifdef FIIO_X5_LCD_GPIO_BITBANG
        gpio_data16((i & 0x20) ? 0xffff : 0x0000);
#else
        if (!slcd_wait())
            return false;

        REG_SLCD_DATA = (i & 0x20) ? 0xffff : 0x0000;
#endif
    }

#ifdef FIIO_X5_LCD_GPIO_BITBANG
    return true;
#else
    return slcd_wait();
#endif
}

static bool panel_power_on(void)
{
    unsigned int i;

    __gpio_as_output(LCD_PANEL_POWER);
    __gpio_set_pin(LCD_PANEL_POWER);
    mdelay(5);

#ifdef FIIO_X5_LCD_GPIO_BITBANG
    gpio_bus_init();
#else
    REG_GPIO_PXFUNS(2) = LCD_BUS_MASK;
    REG_GPIO_PXTRGC(2) = LCD_BUS_MASK;
    REG_GPIO_PXSELC(2) = LCD_BUS_MASK;
    REG_GPIO_PXPES(2) = LCD_BUS_MASK;
#endif

    __gpio_as_output(LCD_CHIP_SELECT);
    __gpio_set_pin(LCD_CHIP_SELECT);

    __gpio_as_output(LCD_RESET);
    __gpio_set_pin(LCD_RESET);
    mdelay(10);
    __gpio_clear_pin(LCD_RESET);
    mdelay(10);
    __gpio_set_pin(LCD_RESET);
    mdelay(20);

    __gpio_as_output(LCD_COMMAND_DATA);
    __gpio_set_pin(LCD_COMMAND_DATA);

    __gpio_clear_pin(LCD_CHIP_SELECT);
#ifndef FIIO_X5_LCD_GPIO_BITBANG
    slcd_command_mode();
#endif

    if (FIIO_X5_LCD_BRINGUP_STAGE == 1)
        return true;

    for (i = 0; i < ARRAYLEN(panel_init); ++i)
    {
        if (!panel_write(panel_init[i].reg, panel_init[i].value))
            return false;

        if (panel_init[i].delay_us)
            udelay(panel_init[i].delay_us);
    }

    if (!panel_command(0x0202))
        return false;

    udelay(200);
#ifdef FIIO_X5_LCD_GPIO_BITBANG
    return true;
#else
    slcd_pixel_mode();
    return slcd_wait();
#endif
}

void lcd_init_device(void)
{
    mutex_init(&lcd_mutex);
    lcd_ready = false;
    memset(lcd_shadow_valid, 0, sizeof(lcd_shadow_valid));
    lcd_perf_requests = 0;
    lcd_perf_unchanged = 0;
    lcd_perf_presented = 0;
    lcd_perf_failed = 0;
    lcd_perf_flush_completed = 0;
    lcd_perf_presented_pixels = 0;
    lcd_perf_sample_requests = 0;
    lcd_perf_sample_unchanged = 0;
    lcd_perf_sample_presented = 0;
    lcd_perf_sample_failed = 0;
    lcd_perf_sample_flushes = 0;
    lcd_perf_sample_pixels = 0;
    lcd_perf_sample_tick = 0;
    memset(lcd_perf_rates, 0, sizeof(lcd_perf_rates));
#ifdef FIIO_X5_LCD_HYBRID_PIO
    lcd_fast_pio_ready = false;
    lcd_update_count = 0;
    lcd_fast_update_count = 0;
    lcd_fast_failure_count = 0;
    lcd_debug_phase = 0;
#endif

#ifdef FIIO_X5_LCD_LIVE_DIAGNOSTIC
#ifdef FIIO_X5_LCD_TRACE_RETURN
    lcd_trace_init();
#endif
    return;
#endif

#ifndef FIIO_X5_LCD_GPIO_BITBANG
    lcd_controller_init_pio();
#endif

    lcd_ready = panel_power_on();
    if (lcd_ready)
    {
        (void)backlight_hw_init();
        backlight_hw_on();
    }
}

void lcd_update(void)
{
    lcd_update_rect(0, 0, LCD_WIDTH, LCD_HEIGHT);
}

static bool lcd_shadow_pixel_valid(unsigned int index)
{
    return (lcd_shadow_valid[index >> 3] & (1u << (index & 7))) != 0;
}

static void lcd_shadow_stage_rect(int x, int y, int width, int height,
                                  lcd_fbaddr_fn fbaddr)
{
    int row;
    int column;

    for (row = 0; row < height; ++row)
    {
        unsigned int index = (y + row) * LCD_WIDTH + x;

        for (column = 0; column < width; ++column, ++index)
        {
            lcd_shadow[index] = *(fb_data *)fbaddr(x + column, y + row);
            lcd_shadow_valid[index >> 3] &= ~(1u << (index & 7));
        }
    }
}

static void lcd_shadow_validate_rect(int x, int y, int width, int height)
{
    int row;
    int column;

    for (row = 0; row < height; ++row)
    {
        unsigned int index = (y + row) * LCD_WIDTH + x;

        for (column = 0; column < width; ++column, ++index)
            lcd_shadow_valid[index >> 3] |= 1u << (index & 7);
    }
}

static bool lcd_damage_tile_changed(int left, int top, int right, int bottom,
                                    lcd_fbaddr_fn fbaddr)
{
    int x;
    int y;

    for (y = top; y < bottom; ++y)
    {
        unsigned int index = y * LCD_WIDTH + left;

        for (x = left; x < right; ++x, ++index)
        {
            if (!lcd_shadow_pixel_valid(index) ||
                lcd_shadow[index] != *(fb_data *)fbaddr(x, y))
                return true;
        }
    }

    return false;
}

/* Send an already clipped rectangle. lcd_mutex must be held by the caller. */
static bool lcd_flush_rect_locked(int x, int y, int width, int height,
                                  lcd_fbaddr_fn fbaddr)
{
    int row;
    int column;
#ifdef FIIO_X5_LCD_HYBRID_PIO
    bool use_fast_pio;
    unsigned int fast_wait_budget = SLCD_FRAME_WAIT_BUDGET;
#endif

#ifdef FIIO_X5_LCD_HYBRID_PIO
    ++lcd_update_count;
    lcd_debug_phase = 0x200;
#endif

    /* Freeze this damage run before touching the slow panel bus. The GUI may
     * draw the next frame while the transfer is in progress. */
    lcd_shadow_stage_rect(x, y, width, height, fbaddr);

    if (!panel_set_window(x, y, width, height))
    {
        lcd_ready = false;
        return false;
    }

#ifdef FIIO_X5_LCD_HYBRID_PIO
    lcd_debug_phase = 0x201;
    use_fast_pio = lcd_fast_pio_ready;
    if (use_fast_pio)
    {
        ++lcd_fast_update_count;
        lcd_debug_phase = 0x300;
        if (!slcd_pixel_bus_begin())
        {
            ++lcd_fast_failure_count;
            lcd_fast_pio_ready = false;
            use_fast_pio = false;
            lcd_debug_phase = 0x3e0;
        }
        else
        {
            lcd_debug_phase = 0x301;
        }
    }
#elif !defined(FIIO_X5_LCD_GPIO_BITBANG)
    slcd_pixel_mode();
#endif

    /* GRAM advances from right to left across the 360-pixel physical axis.
     * Stream logical columns so each physical row receives exactly one
     * complete logical Y column. */
#ifdef FIIO_X5_LCD_HYBRID_PIO
    if (use_fast_pio)
    {
        for (column = 0; column < width; ++column)
        {
            for (row = 0; row < height; ++row)
            {
                fb_data *pixel = &lcd_shadow[(y + row) * LCD_WIDTH +
                                             x + column];

                if (!slcd_wait_budget(&fast_wait_budget))
                    goto fast_pio_failed_active;

                REG_SLCD_DATA = *pixel;
            }
        }

        if (!slcd_pixel_bus_end())
            goto fast_pio_failed_ended;

        lcd_debug_phase = 0x302;
        lcd_shadow_validate_rect(x, y, width, height);
        ++lcd_perf_flush_completed;
        lcd_perf_presented_pixels += (uint64_t)width * height;
        return true;

fast_pio_failed_active:
        (void)slcd_pixel_bus_end();
fast_pio_failed_ended:
        ++lcd_fast_failure_count;
        lcd_fast_pio_ready = false;
        lcd_debug_phase = 0x3e1;

        /* The failed transfer may have advanced GRAM. Restart the same rect
         * from its first pixel on the proven GPIO path. */
        if (!panel_set_window(x, y, width, height))
        {
            lcd_ready = false;
            return false;
        }
    }

    for (column = 0; column < width; ++column)
    {
        for (row = 0; row < height; ++row)
        {
            fb_data *pixel = &lcd_shadow[(y + row) * LCD_WIDTH +
                                         x + column];
            gpio_data16(*pixel);
        }
    }
    lcd_debug_phase = 0x202;
    lcd_shadow_validate_rect(x, y, width, height);
    ++lcd_perf_flush_completed;
    lcd_perf_presented_pixels += (uint64_t)width * height;
    return true;
#else
    for (column = 0; column < width; ++column)
    {
        for (row = 0; row < height; ++row)
        {
            fb_data *pixel = &lcd_shadow[(y + row) * LCD_WIDTH +
                                         x + column];
#if defined(FIIO_X5_LCD_GPIO_BITBANG)
            gpio_data16(*pixel);
#else
            if (!slcd_wait())
            {
                lcd_ready = false;
                return false;
            }

            REG_SLCD_DATA = *pixel;
#endif
        }
    }
#if !defined(FIIO_X5_LCD_GPIO_BITBANG)
    if (!slcd_wait())
    {
        lcd_ready = false;
        return false;
    }
#endif
    lcd_shadow_validate_rect(x, y, width, height);
    ++lcd_perf_flush_completed;
    lcd_perf_presented_pixels += (uint64_t)width * height;
    return true;
#endif
}

void lcd_update_rect(int x, int y, int width, int height)
{
    bool dirty[LCD_DAMAGE_ROWS][LCD_DAMAGE_COLS];
    int first_tile_x;
    int first_tile_y;
    int last_tile_x;
    int last_tile_y;
    int dirty_count = 0;
    int tile_count = 0;
    int tile_x;
    int tile_y;
    bool all_ok = true;
    lcd_fbaddr_fn fbaddr;

    if (FIIO_X5_LCD_BRINGUP_STAGE <= 2 || !lcd_ready)
        return;

    if (x < 0)
    {
        width += x;
        x = 0;
    }
    if (y < 0)
    {
        height += y;
        y = 0;
    }
    if (x + width > LCD_WIDTH)
        width = LCD_WIDTH - x;
    if (y + height > LCD_HEIGHT)
        height = LCD_HEIGHT - y;
    if (width <= 0 || height <= 0)
        return;

    first_tile_x = x / LCD_DAMAGE_TILE_WIDTH;
    first_tile_y = y / LCD_DAMAGE_TILE_HEIGHT;
    last_tile_x = (x + width - 1) / LCD_DAMAGE_TILE_WIDTH;
    last_tile_y = (y + height - 1) / LCD_DAMAGE_TILE_HEIGHT;

    mutex_lock(&lcd_mutex);
    if (!lcd_ready)
    {
        mutex_unlock(&lcd_mutex);
        return;
    }

    ++lcd_perf_requests;
    fbaddr = FB_CURRENTVP_BUFFER->get_address_fn;
    memset(dirty, 0, sizeof(dirty));

    for (tile_y = first_tile_y; tile_y <= last_tile_y; ++tile_y)
    {
        int top = MAX(y, tile_y * LCD_DAMAGE_TILE_HEIGHT);
        int bottom = MIN(y + height,
                         (tile_y + 1) * LCD_DAMAGE_TILE_HEIGHT);

        for (tile_x = first_tile_x; tile_x <= last_tile_x; ++tile_x)
        {
            int left = MAX(x, tile_x * LCD_DAMAGE_TILE_WIDTH);
            int right = MIN(x + width,
                            (tile_x + 1) * LCD_DAMAGE_TILE_WIDTH);

            dirty[tile_y][tile_x] =
                lcd_damage_tile_changed(left, top, right, bottom, fbaddr);
            dirty_count += dirty[tile_y][tile_x] ? 1 : 0;
            ++tile_count;
        }
    }

    if (dirty_count == 0)
    {
        ++lcd_perf_unchanged;
        mutex_unlock(&lcd_mutex);
        return;
    }

    /* Large scene changes are cheaper as one panel transaction. */
    if (dirty_count * 2 >= tile_count)
    {
        if (lcd_flush_rect_locked(x, y, width, height, fbaddr))
            ++lcd_perf_presented;
        else
            ++lcd_perf_failed;
        mutex_unlock(&lcd_mutex);
        return;
    }

    for (tile_y = first_tile_y; tile_y <= last_tile_y && lcd_ready; ++tile_y)
    {
        int top = MAX(y, tile_y * LCD_DAMAGE_TILE_HEIGHT);
        int bottom = MIN(y + height,
                         (tile_y + 1) * LCD_DAMAGE_TILE_HEIGHT);

        tile_x = first_tile_x;
        while (tile_x <= last_tile_x)
        {
            int run_first;
            int run_last;
            int left;
            int right;

            while (tile_x <= last_tile_x && !dirty[tile_y][tile_x])
                ++tile_x;
            if (tile_x > last_tile_x)
                break;

            run_first = tile_x;
            while (tile_x <= last_tile_x && dirty[tile_y][tile_x])
                ++tile_x;
            run_last = tile_x - 1;

            left = MAX(x, run_first * LCD_DAMAGE_TILE_WIDTH);
            right = MIN(x + width,
                        (run_last + 1) * LCD_DAMAGE_TILE_WIDTH);
            if (!lcd_flush_rect_locked(left, top, right - left,
                                       bottom - top, fbaddr))
            {
                all_ok = false;
                break;
            }
        }
    }

    if (all_ok && lcd_ready)
        ++lcd_perf_presented;
    else
        ++lcd_perf_failed;
    mutex_unlock(&lcd_mutex);
}

void fiiox5_lcd_emergency_update(void)
{
#ifdef FIIO_X5_LCD_GPIO_BITBANG
    void *(*fbaddr)(int x, int y);

    if (!lcd_ready)
        return;

#ifdef FIIO_X5_LCD_HYBRID_PIO
    lcd_fast_pio_ready = false;
    lcd_debug_phase = 0xdeb6;
#endif
    /* Recovery runs with IRQs disabled and deliberately bypasses lcd_mutex:
     * it must still paint a final screen if another thread wedged the
     * experimental fast path while owning the lock. */
    memset(lcd_shadow_valid, 0, sizeof(lcd_shadow_valid));
    gpio_bus_init();
    if (!panel_set_window(0, 0, LCD_WIDTH, LCD_HEIGHT))
        return;

    fbaddr = lcd_framebuffer_default.get_address_fn;
    for (int column = 0; column < LCD_WIDTH; ++column)
        for (int row = 0; row < LCD_HEIGHT; ++row)
            gpio_data16(*(fb_data *)fbaddr(column, row));
#endif
}
