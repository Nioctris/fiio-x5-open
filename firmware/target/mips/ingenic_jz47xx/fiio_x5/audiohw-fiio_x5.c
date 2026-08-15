/***************************************************************************
 * Board-specific PCM1792A control for the first-generation FiiO X5.
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY
 * KIND, either express or implied.
 ****************************************************************************/

#include "config.h"
#include "audio.h"
#include "cpu.h"
#include "i2c.h"
#include "kernel.h"
#include "pcm1792.h"
#ifdef FIIO_X5_USB_AUDIO_DIRECT_24
#include "pcm-fiio-x5-direct.h"
#endif

#define GPIO_PCM1792_MD (32 * 1 + 21)
#define GPIO_PCM1792_MC (32 * 1 + 28)
#define GPIO_PCM1792_ML (32 * 1 + 29)
#define GPIO_LINE_MUTE  (32 * 0 + 25)
#define GPIO_HP_MUTE    (32 * 1 + 12)
#define GPIO_HP_POWER   (32 * 5 + 5)
#define GPIO_I2S_ROUTE0 (32 * 4 + 6)
#define GPIO_I2S_ROUTE1 (32 * 5 + 9)
#define GPIO_ANALOG_POWER (32 * 2 + 28)

#define AXP192_ADDR 0x34
#define AXP192_OUTPUT_CTRL 0x12
#define AXP192_LDO2_ENABLE (1 << 2)

static unsigned char axp_output_ctrl_saved;
static bool axp_output_ctrl_valid;
static bool axp_ldo2_changed;

void pll1_init(unsigned int freq);
bool pll1_init_bounded(unsigned int freq, unsigned int poll_limit,
                       bool *previous_restored);
void pll1_disable(void);

static void analog_power_enable(void)
{
    unsigned char value;
    unsigned char write_buf[2];

    axp_output_ctrl_valid = false;
    axp_ldo2_changed = false;

    if (i2c_readmem(AXP192_ADDR, AXP192_OUTPUT_CTRL, &value, 1) == 0)
    {
        axp_output_ctrl_saved = value;
        axp_output_ctrl_valid = true;

        if (!(value & AXP192_LDO2_ENABLE))
        {
            write_buf[0] = AXP192_OUTPUT_CTRL;
            write_buf[1] = value | AXP192_LDO2_ENABLE;
            axp_ldo2_changed = i2c_write(AXP192_ADDR, write_buf, 2) == 0;
        }
    }

    __gpio_as_output(GPIO_ANALOG_POWER);
    __gpio_set_pin(GPIO_ANALOG_POWER);
    mdelay(10);
}

static void analog_power_restore(void)
{
    unsigned char write_buf[2];

    if (axp_output_ctrl_valid && axp_ldo2_changed)
    {
        write_buf[0] = AXP192_OUTPUT_CTRL;
        write_buf[1] = axp_output_ctrl_saved;
        i2c_write(AXP192_ADDR, write_buf, 2);
    }

    __gpio_clear_pin(GPIO_ANALOG_POWER);
}

void pcm1792_set_ml_dir(const int dir)
{
    if (dir)
        __gpio_as_input(GPIO_PCM1792_ML);
    else
        __gpio_as_output(GPIO_PCM1792_ML);

    __gpio_as_output(GPIO_PCM1792_MC);
    __gpio_as_output(GPIO_PCM1792_MD);
}

void pcm1792_set_ml(const int value)
{
    if (value)
        __gpio_set_pin(GPIO_PCM1792_ML);
    else
        __gpio_clear_pin(GPIO_PCM1792_ML);
}

void pcm1792_set_mc(const int value)
{
    if (value)
        __gpio_set_pin(GPIO_PCM1792_MC);
    else
        __gpio_clear_pin(GPIO_PCM1792_MC);
}

void pcm1792_set_md(const int value)
{
    if (value)
        __gpio_set_pin(GPIO_PCM1792_MD);
    else
        __gpio_clear_pin(GPIO_PCM1792_MD);
}

void pcm1792_target_init(void)
{
    __gpio_as_output(GPIO_LINE_MUTE);
    __gpio_as_output(GPIO_HP_MUTE);
    __gpio_as_output(GPIO_HP_POWER);
    __gpio_set_pin(GPIO_LINE_MUTE);
    __gpio_set_pin(GPIO_HP_MUTE);

    analog_power_enable();
    __gpio_set_pin(GPIO_HP_POWER);

    /* Select the PCM/I2S path instead of the S/PDIF path. */
    __gpio_as_output(GPIO_I2S_ROUTE0);
    __gpio_as_output(GPIO_I2S_ROUTE1);
    __gpio_clear_pin(GPIO_I2S_ROUTE0);
    __gpio_set_pin(GPIO_I2S_ROUTE1);

    pcm1792_set_ml_dir(0);
    pcm1792_set_md(1);
    pcm1792_set_mc(1);
    pcm1792_set_ml(1);

    /* These pin functions match the stock X5 firmware. */
    __gpio_as_func1(3 * 32 + 12); /* BCLK */
    __gpio_as_func0(3 * 32 + 13); /* LRCLK */
    __gpio_as_func2(4 * 32 + 5);  /* MCLK */
    __gpio_as_func0(4 * 32 + 7);  /* SDATA out */

    __cpm_select_i2sclk_pll();
    __cpm_select_i2sclk_pll1();
    __cpm_enable_pll_change();
    __cpm_set_i2sdiv(15 - 1);
    __cpm_start_aic();

    __aic_play_lastsample();
    __i2s_enable_sclk();
    __i2s_external_codec();
    __i2s_select_i2s();
    __i2s_as_master();
    __i2s_enable_transmit_dma();
    __i2s_set_transmit_trigger(24);
    __i2s_set_oss_sample_size(16);
    __i2s_set_i2sdiv(4 - 1);
    __i2s_enable();
}

static void pcm1792_target_apply_clock(unsigned int pll1_speed,
                                        unsigned short mclk_div,
                                        unsigned short bclk_div)
{
    audiohw_mute();
    __i2s_stop_bitclk();
    pll1_init(pll1_speed);
    __cpm_select_i2sclk_pll();
    __cpm_select_i2sclk_pll1();
    __cpm_enable_pll_change();
    __cpm_set_i2sdiv(mclk_div - 1);
    __i2s_set_i2sdiv(bclk_div - 1);
    __i2s_start_bitclk();
    mdelay(20);
    audiohw_unmute();
}

void pcm1792_target_set_frequency(int fsel)
{
    unsigned int pll1_speed;
    unsigned short mclk_div;
    unsigned short bclk_div;

    switch (fsel) {
    case HW_FREQ_44:
        /* Keeping PLL1 at 508 MHz gives its integer M/N stage much finer
         * resolution than requesting the divided 169.3 MHz clock. */
        pll1_speed = 508000000;
        mclk_div = 45;
        bclk_div = 4;
        break;
    case HW_FREQ_88:
        /* Double-rate uses the same 44.1-kHz-family MCLK and a doubled BCLK. */
        pll1_speed = 508000000;
        mclk_div = 45;
        bclk_div = 2;
        break;
    case HW_FREQ_48:
        pll1_speed = 516000000 / 2 / 3;
        mclk_div = 7;
        bclk_div = 4;
        break;
    case HW_FREQ_96:
        /* Same 12.2857 MHz MCLK as 48 kHz; BCLK becomes 64fs at 96 kHz. */
        pll1_speed = 516000000 / 2 / 3;
        mclk_div = 7;
        bclk_div = 2;
        break;
    default:
        return;
    }

    pcm1792_target_apply_clock(pll1_speed, mclk_div, bclk_div);
}

#ifdef FIIO_X5_USB_AUDIO_DIRECT_24
#define USB_DIRECT_PLL1_LOCK_POLLS 1000000U

static bool pcm1792_target_apply_clock_bounded(unsigned int pll1_speed,
                                                unsigned short mclk_div,
                                                unsigned short bclk_div)
{
    bool previous_restored;

    audiohw_mute();
    __i2s_stop_bitclk();
    if (!pll1_init_bounded(pll1_speed, USB_DIRECT_PLL1_LOCK_POLLS,
                           &previous_restored))
    {
        /* Dividers were deliberately not touched. Resume/unmute only if the
         * bounded rollback also observed the previous PLL locked; otherwise
         * fail silent while USB control remains alive. */
        if (previous_restored)
        {
            __i2s_start_bitclk();
            audiohw_unmute();
        }
        return false;
    }

    __cpm_select_i2sclk_pll();
    __cpm_select_i2sclk_pll1();
    __cpm_enable_pll_change();
    __cpm_set_i2sdiv(mclk_div - 1);
    __i2s_set_i2sdiv(bclk_div - 1);
    __i2s_start_bitclk();
    mdelay(20);
    audiohw_unmute();
    return true;
}

bool fiiox5_pcm24_set_frequency(unsigned long frequency)
{
    if (frequency == 192000)
    {
        /* Same exact M/N as the validated 86-MHz 48/96-kHz clock, with only
         * OD changed from 8 to 4: 172 MHz / 7 / 2 / 64 = 191964.286 Hz.
         * v128's non-locking 516-MHz request is prohibited. */
        return pcm1792_target_apply_clock_bounded(172000000, 7, 2);
    }
    else if (frequency == 48000)
    {
        /* Exact ordinary v126/v127 clock baseline restored on every stop. */
        pcm1792_target_apply_clock(516000000 / 2 / 3, 7, 4);
        return true;
    }

    return false;
}
#endif

void audiohw_postinit(void)
{
    mdelay(25);
    __gpio_clear_pin(GPIO_LINE_MUTE);
    mdelay(25);
    __gpio_clear_pin(GPIO_HP_MUTE);
}

void audiohw_close(void)
{
    audiohw_mute();
    __gpio_set_pin(GPIO_LINE_MUTE);
    __gpio_set_pin(GPIO_HP_MUTE);
    mdelay(5);
    __gpio_clear_pin(GPIO_HP_POWER);
    __i2s_disable();
    __cpm_stop_aic();
    pll1_disable();
    analog_power_restore();
}
