/***************************************************************************
 * PWM backlight control for the first-generation FiiO X5.
 *
 * Stock firmware configures TCU/PWM channel 1 on PE1 at 50 kHz. The initial
 * implementation keeps the panel at full brightness; settings support can be
 * added after the LCD path is device-validated.
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY
 * KIND, either express or implied.
 ****************************************************************************/

#include "config.h"
#include "backlight-target.h"
#include "cpu.h"
#include "kernel.h"

#define BACKLIGHT_PWM 1
#define BACKLIGHT_PIN (1u << 1)
#define BACKLIGHT_PERIOD (CFG_EXTAL / 50000)
#define BACKLIGHT_STOCK_MAX_HALF 22

static volatile uint32_t backlight_diag[5];

void fiiox5_backlight_diag_state(uint32_t *state)
{
    unsigned int i;

    for (i = 0; i < ARRAYLEN(backlight_diag); ++i)
        state[i] = backlight_diag[i];
}

bool backlight_hw_init(void)
{
    REG_TCU_TECR = BACKLIGHT_PIN;
    REG_GPIO_PXFUNS(4) = BACKLIGHT_PIN;
    REG_GPIO_PXTRGC(4) = BACKLIGHT_PIN;
    REG_GPIO_PXSELC(4) = BACKLIGHT_PIN;
    REG_GPIO_PXPES(4) = BACKLIGHT_PIN;
    __tcu_start_timer_clock(BACKLIGHT_PWM);
    REG_TCU_TCSR(BACKLIGHT_PWM) = TCSR_EXT_EN;
    REG_TCU_TDFR(BACKLIGHT_PWM) = BACKLIGHT_PERIOD;
    REG_TCU_TDHR(BACKLIGHT_PWM) = 0;
    REG_TCU_TCNT(BACKLIGHT_PWM) = 0;
    REG_TCU_TMSR = (BACKLIGHT_PIN << 16) | BACKLIGHT_PIN;
    REG_TCU_TFCR = (BACKLIGHT_PIN << 16) | BACKLIGHT_PIN;
    REG_TCU_TCSR(BACKLIGHT_PWM) = TCSR_EXT_EN | TCSR_SD_ABRUPT |
                                  TCSR_PWM_EN;
    return true;
}

void backlight_hw_on(void)
{
    REG_TCU_TCSR(BACKLIGHT_PWM) = TCSR_EXT_EN | TCSR_SD_ABRUPT;
    REG_TCU_TDHR(BACKLIGHT_PWM) = BACKLIGHT_STOCK_MAX_HALF;
    REG_TCU_TCNT(BACKLIGHT_PWM) = 0;
    REG_TCU_TESR = BACKLIGHT_PIN;
    REG_TCU_TCSR(BACKLIGHT_PWM) = TCSR_EXT_EN | TCSR_SD_ABRUPT |
                                  TCSR_PWM_EN;
    backlight_diag[0] = ((uint32_t)REG_TCU_TCSR(BACKLIGHT_PWM) << 16) |
                        REG_TCU_TCNT(BACKLIGHT_PWM);
    backlight_diag[1] = ((uint32_t)REG_TCU_TDHR(BACKLIGHT_PWM) << 16) |
                        REG_TCU_TDFR(BACKLIGHT_PWM);
}

void backlight_hw_off(void)
{
    REG_TCU_TCSR(BACKLIGHT_PWM) = TCSR_EXT_EN | TCSR_SD_ABRUPT;
    REG_TCU_TECR = BACKLIGHT_PIN;
    REG_GPIO_PXDATC(4) = BACKLIGHT_PIN;
    REG_GPIO_PXFUNC(4) = BACKLIGHT_PIN;
    REG_GPIO_PXTRGC(4) = BACKLIGHT_PIN;
    REG_GPIO_PXSELC(4) = BACKLIGHT_PIN;
    REG_GPIO_PXDIRS(4) = BACKLIGHT_PIN;
    REG_GPIO_PXPES(4) = BACKLIGHT_PIN;
    REG_GPIO_PXDATC(4) = BACKLIGHT_PIN;
}

void backlight_hw_static_test(void)
{
    backlight_hw_off();
    REG_GPIO_PXDATS(4) = BACKLIGHT_PIN;
    mdelay(1);
    backlight_diag[2] = REG_GPIO_PXPIN(4);
    backlight_diag[3] = REG_GPIO_PXDAT(4);
    backlight_diag[4] = ((REG_GPIO_PXFUN(4) & BACKLIGHT_PIN) ? 1u : 0u) |
                        ((REG_GPIO_PXSEL(4) & BACKLIGHT_PIN) ? 2u : 0u) |
                        ((REG_GPIO_PXDIR(4) & BACKLIGHT_PIN) ? 4u : 0u) |
                        ((REG_GPIO_PXTRG(4) & BACKLIGHT_PIN) ? 8u : 0u);
    mdelay(999);
    REG_GPIO_PXDATC(4) = BACKLIGHT_PIN;
}
