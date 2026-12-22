/***************************************************************************
 *             __________               __   ___.
 *   Open      \______   \ ____   ____ |  | _\_ |__   _______  ___
 *   Source     |       _//  _ \_/ ___\|  |/ /| __ \ /  _ \  \/  /
 *   Jukebox    |    |   (  <_> )  \___|    < | \_\ (  <_> > <  <
 *   Firmware   |____|_  /\____/ \___  >__|_ \|___  /\____/__/\_ \
 *                     \/            \/     \/    \/            \/
 *
 * Copyright (C) 2002 Björn Stenberg
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of the GNU General Public License
 * as published by the Free Software Foundation; either version 2
 * of the License, or (at your option) any later version.
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY
 * KIND, either express or implied.
 *
 ****************************************************************************/
#include "config.h"
#include "system.h"

#include "version.h"
#include "gcc_extensions.h"
#include "storage.h"
#include "disk.h"
#include "file_internal.h"
#include "file.h"
#include "dir.h"
#include "lcd.h"
#include "rtc.h"
#include "debug.h"
#include "logf.h"
#include "led.h"
#include "../kernel-internal.h"
#include "button.h"
#include "core_keymap.h"
#include "tree.h"
#include "filetypes.h"
#include "panic.h"
#include "menu.h"
#include "usb.h"
#include "wifi.h"
#include "powermgmt.h"
#include "adc.h"
#include "i2c.h"
#ifndef DEBUG
#include "serial.h"
#endif
#include "audio.h"
#include "pcm-internal.h"
#include "settings.h"
#include "backlight.h"
#include "status.h"
#include "debug_menu.h"
#include "font.h"
#include "language.h"
#include "wps.h"
#include "playlist.h"
#include "core_alloc.h"
#include "rolo.h"
#include "screens.h"
#include "usb_screen.h"
#include "power.h"
#include "talk.h"
#include "plugin.h"
#include "misc.h"
#include "dircache.h"
#ifdef HAVE_TAGCACHE
#include "tagcache.h"
#include "tagtree.h"
#endif
#include "lang.h"
#include "string.h"
#include "splash.h"
#include "eeprom_settings.h"
#include "icon.h"
#include "viewport.h"
#include "skin_engine/skin_engine.h"
#include "statusbar-skinned.h"
#include "bootchart.h"
#include "logdiskf.h"
#include "bootdata.h"
#if defined(HAVE_DEVICEDATA)
#include "devicedata.h"
#endif

#if (CONFIG_PLATFORM & PLATFORM_ANDROID)
#include "notification.h"
#endif
#include "shortcuts.h"

#ifdef FIIO_X5_USB_MODE_SELECTOR
#include "fiiox5_usb_ui.h"
#endif

#ifdef FIIO_X5_DIAGNOSTICS
extern void fiiox5_diag_marker(unsigned int marker);
#define X5_DIAG_MARK(marker) fiiox5_diag_marker(marker)
#else
#define X5_DIAG_MARK(marker) do { } while (0)
#endif

#ifdef FIIO_X5_USB_MODE_SELECTOR
#define X5_BOOT_HEALTH_PATH ROCKBOX_DIR "/x5-boot-health.bin"
#define X5_BOOT_HEALTH_MAGIC 0x31484258
#define X5_BOOT_HEALTH_XOR 0xa55a39c7
#define X5_BOOT_FAILURE_LIMIT 5

struct x5_boot_health
{
    uint32_t magic;
    uint32_t failures;
    uint32_t check;
};

static bool x5_write_boot_health(uint32_t failures)
{
    struct x5_boot_health health = {
        .magic = X5_BOOT_HEALTH_MAGIC,
        .failures = failures,
        .check = X5_BOOT_HEALTH_MAGIC ^ failures ^ X5_BOOT_HEALTH_XOR,
    };
    int fd = open(X5_BOOT_HEALTH_PATH, O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (fd < 0)
    {
        mkdir(ROCKBOX_DIR);
        fd = open(X5_BOOT_HEALTH_PATH, O_WRONLY | O_CREAT | O_TRUNC, 0666);
    }
    if (fd < 0)
        return false;
    bool ok = write(fd, &health, sizeof(health)) == (ssize_t)sizeof(health);
    if (ok)
        ok = fsync(fd) == 0;
    close(fd);
    return ok;
}

static bool x5_begin_boot_health(void)
{
    struct x5_boot_health health;
    uint32_t failures = 0;
    int fd = open(X5_BOOT_HEALTH_PATH, O_RDONLY);
    if (fd >= 0)
    {
        bool valid = read(fd, &health, sizeof(health)) ==
                     (ssize_t)sizeof(health);
        close(fd);
        valid = valid && health.magic == X5_BOOT_HEALTH_MAGIC &&
                health.check == (health.magic ^ health.failures ^
                                 X5_BOOT_HEALTH_XOR);
        if (valid)
            failures = health.failures;
    }
    if (failures < X5_BOOT_FAILURE_LIMIT)
        failures++;
    if (!x5_write_boot_health(failures))
        return false;
    return failures >= X5_BOOT_FAILURE_LIMIT;
}

static void x5_mark_boot_healthy(void)
{
    x5_write_boot_health(0);
}

#endif

#ifdef FIIO_X5_USB_STATE_TRACE
#include "usbstack/usb_audio.h"
#define X5_USB_AUDIO_STATE ((volatile uint32_t *)0xa3f00800)
#define X5_USB_AUDIO_TRACE_HEADER_WORDS 8
#define X5_USB_AUDIO_TRACE_RECORD_WORDS 40
#ifdef FIIO_X5_USB_TRACE_RETURN
#define X5_USB_AUDIO_TRACE_RECORDS 8
#else
#define X5_USB_AUDIO_TRACE_RECORDS 90
#endif

extern void fiiox5_usb_out_state(uint32_t *state);

static void x5_init_usb_audio_trace(void)
{
    volatile uint32_t *trace = X5_USB_AUDIO_STATE;

    memset((void *)trace, 0, (X5_USB_AUDIO_TRACE_HEADER_WORDS +
           X5_USB_AUDIO_TRACE_RECORD_WORDS * X5_USB_AUDIO_TRACE_RECORDS) *
           sizeof(*trace));
    trace[0] = 0x32554258; /* "XBU2" */
    trace[1] = 2;
    trace[2] = 0;
    trace[3] = HZ;
    asm volatile("sync" ::: "memory");
}

static void x5_capture_usb_audio_state(unsigned int slot)
{
    volatile uint32_t *header = X5_USB_AUDIO_STATE;
    volatile uint32_t *trace = header + X5_USB_AUDIO_TRACE_HEADER_WORDS +
                               slot * X5_USB_AUDIO_TRACE_RECORD_WORDS;
    unsigned char axp_output_ctrl = 0xee;
    int axp_read_result;

    trace[0] = usb_audio_get_active();
    trace[1] = usb_audio_get_playing();
    trace[2] = usb_audio_get_main_intf();
    trace[3] = usb_audio_get_alt_intf();
    trace[4] = usb_audio_get_playback_sampling_frequency();
    trace[5] = usb_audio_get_out_ep();
    trace[6] = usb_audio_get_in_ep();
    trace[7] = usb_audio_get_prebuffering();
    trace[8] = usb_audio_get_frames_dropped();
    trace[9] = usb_audio_get_underflow();
    trace[10] = usb_audio_get_overflow();
    trace[11] = usb_audio_get_samplesperframe();
    trace[12] = usb_audio_get_samples_rx_perframe();
    trace[13] = REG32(0xb0020004); /* AIC_CR */
    trace[14] = REG32(0xb0020014); /* AIC_SR */
    trace[15] = REG32(0xb002001c); /* AIC_I2SSR */
    trace[16] = REG32(0xb3420010); /* DMA0_DCCSR */
    trace[17] = REG32(0xb3420000); /* DMA0_DSAR */
    trace[18] = REG32(0xb3420008); /* DMA0_DTCR */
    trace[19] = REG32(0xb0010110); /* PB_DAT */
    trace[20] = REG32(0xb0010510); /* PF_DAT */
    trace[21] = REG32(0xb0010210); /* PC_DAT */
    axp_read_result = i2c_readmem(0x34, 0x12, &axp_output_ctrl, 1);
    trace[22] = axp_output_ctrl;
    trace[23] = axp_read_result;
    trace[24] = current_tick;
    fiiox5_usb_out_state((uint32_t *)&trace[25]);
    asm volatile("sync" ::: "memory");
    header[2] = slot + 1;
    asm volatile("sync" ::: "memory");
}
#endif

#ifdef FIIO_X5_LOCAL_TONE_DIAGNOSTIC
#include "audiohw.h"
#define X5_TONE_FRAMES 4410
#define X5_TONE_BLOCKS 40
#define X5_AUDIO_TRACE ((volatile uint32_t *)0xa3f00800)

static int16_t x5_tone_buffer[X5_TONE_FRAMES * 2] CACHEALIGN_ATTR;
static int x5_tone_blocks_left;

static void x5_tone_more(const void **start, size_t *size)
{
    if (--x5_tone_blocks_left > 0)
    {
        *start = x5_tone_buffer;
        *size = sizeof(x5_tone_buffer);
    }
    else
    {
        *start = NULL;
        *size = 0;
    }
}

static void x5_capture_audio_state(void)
{
    volatile uint32_t *trace = X5_AUDIO_TRACE;
    unsigned char axp_output_ctrl = 0xee;
    int axp_read_result;

    trace[0] = 0x58354155; /* "UA5X" */
    trace[1] = REG32(0xb0000030); /* CPM_CPPCR1 */
    trace[2] = REG32(0xb0000020); /* CPM_CLKGR0 */
    trace[3] = REG32(0xb0000060); /* CPM_I2SCDR */
    trace[4] = REG32(0xb0020000); /* AIC_FR */
    trace[5] = REG32(0xb0020004); /* AIC_CR */
    trace[6] = REG32(0xb0020010); /* AIC_I2SCR */
    trace[7] = REG32(0xb0020014); /* AIC_SR */
    trace[8] = REG32(0xb002001c); /* AIC_I2SSR */
    trace[9] = REG32(0xb0020030); /* AIC_I2SDIV */
    trace[10] = REG32(0xb3420000); /* DMA0_DSAR */
    trace[11] = REG32(0xb3420004); /* DMA0_DTAR */
    trace[12] = REG32(0xb3420008); /* DMA0_DTCR */
    trace[13] = REG32(0xb342000c); /* DMA0_DRSR */
    trace[14] = REG32(0xb3420010); /* DMA0_DCCSR */
    trace[15] = REG32(0xb3420014); /* DMA0_DCMD */
    trace[16] = REG32(0xb0010100); /* PB_PIN */
    trace[17] = REG32(0xb0010110); /* PB_DAT */
    trace[18] = REG32(0xb0010160); /* PB_DIR */
    trace[19] = REG32(0xb0010500); /* PF_PIN */
    trace[20] = REG32(0xb0010510); /* PF_DAT */
    trace[21] = REG32(0xb0010560); /* PF_DIR */
    trace[22] = REG32(0xb0010200); /* PC_PIN */
    trace[23] = REG32(0xb0010210); /* PC_DAT */
    trace[24] = REG32(0xb0010260); /* PC_DIR */
    axp_read_result = i2c_readmem(0x34, 0x12, &axp_output_ctrl, 1);
    trace[25] = axp_output_ctrl;
    trace[26] = axp_read_result;
}

static void x5_play_local_tone(void)
{
    for (unsigned int frame = 0; frame < X5_TONE_FRAMES; ++frame)
    {
        int16_t sample = ((frame / 22) & 1) ? -4096 : 4096;
        x5_tone_buffer[frame * 2] = sample;
        x5_tone_buffer[frame * 2 + 1] = sample;
    }

    x5_tone_blocks_left = X5_TONE_BLOCKS;
    pcm_play_data(x5_tone_more, NULL,
                  x5_tone_buffer, sizeof(x5_tone_buffer));
    sleep(HZ);
    x5_capture_audio_state();
    sleep(HZ * 4);
    pcm_play_stop();
    audiohw_close();
}
#endif

#ifdef IPOD_ACCESSORY_PROTOCOL
#include "iap.h"
#endif

#include "audio_thread.h"
#include "playback.h"
#include "tdspeed.h"
#if defined(HAVE_RECORDING) && !defined(SIMULATOR)
#include "pcm_record.h"
#endif

#ifdef BUTTON_REC
    #define SETTINGS_RESET BUTTON_REC
#elif (CONFIG_KEYPAD == GIGABEAT_PAD)
    #define SETTINGS_RESET BUTTON_A
#endif

#if CONFIG_TUNER
#include "radio.h"
#endif
#if (CONFIG_STORAGE & STORAGE_MMC)
#include "ata_mmc.h"
#endif

#ifdef HAVE_REMOTE_LCD
#include "lcd-remote.h"
#endif

#if CONFIG_USBOTG == USBOTG_ISP1362
#include "isp1362.h"
#endif

#if CONFIG_USBOTG == USBOTG_M5636
#include "m5636.h"
#endif

#ifdef HAVE_HARDWARE_CLICK
#include "piezo.h"
#endif

#if (CONFIG_PLATFORM & PLATFORM_NATIVE)
#define MAIN_NORETURN_ATTR NORETURN_ATTR
#else
/* gcc adds an implicit 'return 0;' at the end of main(), causing a warning
 * with noreturn attribute */
#define MAIN_NORETURN_ATTR
#endif

#if (CONFIG_PLATFORM & PLATFORM_HOSTED)
#ifdef HAVE_MULTIVOLUME
#include "pathfuncs.h" /* for init_volume_names */
#endif
#endif

#if (CONFIG_PLATFORM & PLATFORM_SDL)
#ifdef SIMULATOR
#include "sim_tasks.h"
#endif
#include "system-sdl.h"
#define HAVE_ARGV_MAIN
/* Don't use SDL_main on windows -> no more stdio redirection */
#if defined(WIN32)
#undef main
#endif
#endif /* SDL */

// #define AUTOROCK /* define this to check for "autostart.rock" on boot */
/* Alternatively, you can define autostart plugin path and its argument: */
// #define AUTOROCK     VIEWERS_DATA_DIR"/imageviewer.rock"
// #define AUTOROCK_ARG "/jpegs/sample.jpg"

static void init(void);
/* main(), and various functions called by main() and init() may be
 * be INIT_ATTR. These functions must not be called after the final call
 * to root_menu() at the end of main()
 * see definition of INIT_ATTR in config.h */
#ifdef HAVE_ARGV_MAIN
int main(int argc, char *argv[]) INIT_ATTR MAIN_NORETURN_ATTR ;
int main(int argc, char *argv[])
{
    sys_handle_argv(argc, argv);
#else
int main(void) INIT_ATTR MAIN_NORETURN_ATTR;
int main(void)
{
#endif
    CHART(">init");
    init();
    CHART("<init");
    X5_DIAG_MARK(0x36);
    FOR_NB_SCREENS(i)
    {
        screens[i].clear_display();
        screens[i].update();
    }
    X5_DIAG_MARK(0x37);
    list_init();
    X5_DIAG_MARK(0x38);
    tree_init();
    X5_DIAG_MARK(0x39);
#ifdef FIIO_X5_USB_MODE_SELECTOR
    x5_mark_boot_healthy();
#endif
#if defined(HAVE_DEVICEDATA) && !defined(BOOTLOADER) /* SIMULATOR */
    verify_device_data();
#endif
    /* Keep the order of this 3
     * Must be done before any code uses the multi-screen API */
#ifdef HAVE_USBSTACK
    /* All threads should be created and public queues registered by now */
    usb_start_monitoring();
    X5_DIAG_MARK(0x3a);
#endif

#if !defined(DISABLE_ACTION_REMAP) && defined(CORE_KEYREMAP_FILE)
    if (file_exists(CORE_KEYREMAP_FILE))
    {
        int mapct = core_load_key_remap(CORE_KEYREMAP_FILE);
        if (mapct <= 0)
            splashf(HZ, "key remap failed: %d,  %s", mapct, CORE_KEYREMAP_FILE);
    }
#endif

#if !defined(BOOTLOADER)
    allocate_playback_log();
    X5_DIAG_MARK(0x3b);
    if (!file_exists(ROCKBOX_DIR"/playername.txt"))
    {
        int fd = open(ROCKBOX_DIR"/playername.txt", O_CREAT|O_WRONLY|O_TRUNC, 0666);
        if(fd >= 0)
        {
            fdprintf(fd, "%s", MODEL_NAME);
            close(fd);
        }
    }
    X5_DIAG_MARK(0x3c);
#endif

#ifdef AUTOROCK
    {
        const char *file = ""AUTOROCK;
        file = *file
                ? file
                :
#ifdef APPLICATION
                                ROCKBOX_DIR
#else
                                PLUGIN_APPS_DIR
#endif
                                    "/autostart.rock";
        if (file_exists(file)) /* no complaint if it doesn't exist */
        {
            plugin_load(file,
#ifdef AUTOROCK_ARG
                AUTOROCK_ARG
#else
                NULL
#endif
                ); /* start if it does */
        }
    }
#endif /* #ifdef AUTOROCK */

    global_status.last_volume_change = 0;
    validate_start_directory_init();
    X5_DIAG_MARK(0x3d);
#ifdef FIIO_X5_USB_MODE_SELECTOR
    /* Keep the known-good Dev profile throughout initialization. Applying a
     * saved DAC profile from settings_apply() used to tear down/rebuild USB
     * while boot-health, playername, tree, and UI startup were still active;
     * a manual post-boot DAC switch is clean on the same hardware state.
     * Also keep first-setup boots in Dev until the resource directory exists,
     * so codecs can always be installed through the monitor. */
    if (!dir_exists(ROCKBOX_DIR))
        global_settings.usb_mode = USB_MODE_DEBUG;
    /* Files hands the cards to the computer. That is a choice for the moment,
     * not a state to start the player in with a cable connected. */
    else if (global_settings.usb_mode == USB_MODE_MASS_STORAGE)
        global_settings.usb_mode = USB_MODE_CHARGE;
    usb_set_mode(global_settings.usb_mode);
    if (global_settings.usb_mode == USB_MODE_DAC)
        fiiox5_usb_dac_screen();
    else
        splashf(HZ / 2, "USB MODE\n%s",
                fiiox5_usb_mode_name(global_settings.usb_mode));
#endif
    /* no calls INIT_ATTR functions after this point anymore!
     * see definition of INIT_ATTR in config.h */
    CHART(">root_menu");
    X5_DIAG_MARK(0x3e);
    root_menu();
}

/* The disk isn't ready at boot, rblogo is stored in bin and erased after boot */
int show_logo_boot( void ) INIT_ATTR;
int show_logo_boot( void )
{
    unsigned char version[32];
    int font_h, ver_w;
    snprintf(version, sizeof(version), "Ver. %s", rbversion);
    ver_w = font_getstringsize(version, NULL, &font_h, FONT_SYSFIXED);
    lcd_clear_display();
    lcd_setfont(FONT_SYSFIXED);
#if defined(SANSA_CLIP) || defined(SANSA_CLIPV2) || defined(SANSA_CLIPPLUS)
    /* display the logo in the blue area of the screen (bottom 48 pixels) */
    if (ver_w > LCD_WIDTH)
        lcd_putsxy(0, 0, rbversion);
    else
        lcd_putsxy((LCD_WIDTH/2) - (ver_w/2), 0, version);
    lcd_bmp(&bm_rockboxlogo, (LCD_WIDTH - BMPWIDTH_rockboxlogo) / 2, 16);
#else
    lcd_bmp(&bm_rockboxlogo, (LCD_WIDTH - BMPWIDTH_rockboxlogo) / 2, 10);
    if (ver_w > LCD_WIDTH)
        lcd_putsxy(0, LCD_HEIGHT-font_h, rbversion);
    else
        lcd_putsxy((LCD_WIDTH/2) - (ver_w/2), LCD_HEIGHT-font_h, version);
#endif
    lcd_setfont(FONT_UI);
    lcd_update();
#ifdef HAVE_REMOTE_LCD
    lcd_remote_clear_display();
    lcd_remote_bmp(&bm_remote_rockboxlogo, 0, 10);
    lcd_remote_setfont(FONT_SYSFIXED);
    if (ver_w > LCD_REMOTE_WIDTH)
        lcd_remote_putsxy(0, LCD_REMOTE_HEIGHT-font_h, rbversion);
    else
        lcd_remote_putsxy((LCD_REMOTE_WIDTH/2) - (ver_w/2),
                      LCD_REMOTE_HEIGHT-font_h, version);
    lcd_remote_setfont(FONT_UI);
    lcd_remote_update();
#endif
#ifdef SIMULATOR
    sleep(HZ); /* sim is too fast to see logo */
#endif
    return 0;
}

#ifdef HAVE_DIRCACHE
static int INIT_ATTR init_dircache(bool preinit)
{
    if (preinit)
        dircache_init(MAX(global_status.dircache_size, 0));

    if (!global_settings.dircache)
        return -1;

    int result = -1;

#ifdef HAVE_EEPROM_SETTINGS
    if (firmware_settings.initialized &&
        firmware_settings.disk_clean &&
        preinit)
    {
        result = dircache_load();
        if (result < 0)
            firmware_settings.disk_clean = false;
    }
    else
#endif /* HAVE_EEPROM_SETTINGS */
    if (!preinit)
    {
        result = dircache_enable();
        if (result != 0)
        {
            if (result > 0)
            {
                /* Print "Scanning disk..." to the display. */
                splash(0, str(LANG_SCANNING_DISK));
                dircache_wait();
                backlight_on();
                show_logo_boot();
            }

            struct dircache_info info;
            dircache_get_info(&info);
            global_status.dircache_size = info.size;
            status_save(true);
        }
        /* else don't wait or already enabled by load */
    }

    return result;
}
#endif /* HAVE_DIRCACHE */

#ifdef HAVE_TAGCACHE
static void init_tagcache(void) INIT_ATTR;
static void init_tagcache(void)
{
    bool clear = false;
#if 0
    long talked_tick = 0;
#endif
    tagcache_init();

    while (!tagcache_is_initialized())
    {
        int ret = tagcache_get_commit_step();

        if (ret > 0)
        {
#if 0 /* FIXME: Audio isn't even initialized yet! */
            /* hwcodec can't use voice here, as the database commit
             * uses the audio buffer. */
            if(global_settings.talk_menu
               && (talked_tick == 0
                   || TIME_AFTER(current_tick, talked_tick+7*HZ)))
            {
                talked_tick = current_tick;
                talk_id(LANG_TAGCACHE_INIT, false);
                talk_number(ret, true);
                talk_id(VOICE_OF, true);
                talk_number(tagcache_get_max_commit_step(), true);
            }
#endif
            if (lang_is_rtl())
            {
                splash_progress(ret, tagcache_get_max_commit_step(),
                               "[%d/%d] %s", ret, tagcache_get_max_commit_step(),
                               str(LANG_TAGCACHE_INIT));
            }
            else
            {
                splash_progress(ret, tagcache_get_max_commit_step(),
                                "%s [%d/%d]", str(LANG_TAGCACHE_INIT), ret,
                                tagcache_get_max_commit_step());
            }
            clear = true;
        }
        sleep(HZ/4);
    }
    tagtree_init();

    if (clear)
    {
        backlight_on();
        show_logo_boot();
    }
}
#endif /* HAVE_TAGCACHE */

#if (CONFIG_PLATFORM & PLATFORM_HOSTED)

static void init(void)
{
    system_init();
    core_allocator_init();
    kernel_init();
#ifdef APPLICATION
    paths_init();
#endif
    enable_irq();
    lcd_init();
#ifdef HAVE_REMOTE_LCD
    lcd_remote_init();
#endif
    FOR_NB_SCREENS(i)
        global_status.font_id[i] = FONT_SYSFIXED;
    font_init();
    show_logo_boot();
    button_init();
    powermgmt_init();
    backlight_init();
    unicode_init();
#ifdef HAVE_MULTIVOLUME
    init_volume_names();
#endif
#ifdef SIMULATOR
    sim_tasks_init();
#endif
#if (CONFIG_PLATFORM & PLATFORM_ANDROID)
    notification_init();
#endif
    lang_init(core_language_builtin, language_strings,
              LANG_LAST_INDEX_IN_ARRAY);
#ifdef DEBUG
    debug_init();
#endif
#if CONFIG_TUNER
    radio_init();
#endif
    /* Keep the order of this 3 (viewportmanager handles statusbars)
     * Must be done before any code uses the multi-screen API */
    gui_syncstatusbar_init(&statusbars);
    gui_sync_skin_init();
    sb_skin_init();
    viewportmanager_init();

    storage_init();
    pcm_init();
    dsp_init();
    settings_reset();
    settings_load();
    settings_apply(true);
    init_battery_tables();
#ifdef HAVE_DIRCACHE
    init_dircache(true);
    init_dircache(false);
#endif
#ifdef HAVE_TAGCACHE
    init_tagcache();
#endif
    tree_mem_init();
    filetype_init();
    playlist_init();
    shortcuts_init();

    audio_init();
    talk_announce_voice_invalid(); /* notify user w/ voice prompt if voice file invalid */
    settings_apply_skins();

/* do USB last so prompt (if enabled) can work correctly if USB was inserted with device off,
 * also doesn't hurt that it will display the nice pretty backdrop this way too. */
#ifndef USB_NONE
    usb_init();
    usb_start_monitoring();
#endif
}

#else /* ! (CONFIG_PLATFORM & PLATFORM_HOSTED) */

#include "errno.h"

static void init(void) INIT_ATTR;

#ifdef FIIO_X5_LCD_LIVE_DIAGNOSTIC
extern void fiiox5_lcd_diag_step(unsigned int step);
#endif
#if defined(FIIO_X5_LCD_HYBRID_PIO) && \
    defined(FIIO_X5_LCD_FAST_PIO_AUTOSTART)
extern void fiiox5_lcd_enable_fast_pio(void);
#endif

static void init(void)
{
    int rc;
    bool mounted = false;

    X5_DIAG_MARK(0x10);
    system_init();
    X5_DIAG_MARK(0x11);
    core_allocator_init();
    X5_DIAG_MARK(0x12);
    kernel_init();
    X5_DIAG_MARK(0x13);

#if defined(HAVE_BOOTDATA) && !defined(BOOTLOADER)
    verify_boot_data();
#endif

#if defined(HAVE_DEVICEDATA) && !defined(BOOTLOADER)
    verify_device_data();
#endif

    /* early early early! */
#ifndef FIIO_X5_USB_AUDIO_BRINGUP
    filesystem_init();
#endif
    X5_DIAG_MARK(0x14);

#ifdef HAVE_ADJUSTABLE_CPU_FREQ
    set_cpu_frequency(CPUFREQ_NORMAL);
#ifdef CPU_COLDFIRE
    coldfire_set_pllcr_audio_bits(DEFAULT_PLLCR_AUDIO_BITS);
#endif
    cpu_boost(true);
#endif
    X5_DIAG_MARK(0x15);

    i2c_init();
    X5_DIAG_MARK(0x16);

    power_init();
    X5_DIAG_MARK(0x17);

    enable_irq();
    X5_DIAG_MARK(0x18);
#if defined(CPU_ARM_CLASSIC)
    enable_fiq();
#endif
    /* current_tick should be ticking by now */
    CHART("ticking");

    unicode_init();
    X5_DIAG_MARK(0x19);
    lcd_init();
    X5_DIAG_MARK(0x1a);
#ifdef HAVE_REMOTE_LCD
    lcd_remote_init();
#endif
    FOR_NB_SCREENS(i)
        global_status.font_id[i] = FONT_SYSFIXED;
    font_init();
    X5_DIAG_MARK(0x1b);

    settings_reset();
    X5_DIAG_MARK(0x1c);

    CHART(">show_logo");
    show_logo_boot();
    X5_DIAG_MARK(0x1d);
    CHART("<show_logo");
    lang_init(core_language_builtin, language_strings,
              LANG_LAST_INDEX_IN_ARRAY);
    X5_DIAG_MARK(0x1e);

#ifdef DEBUG
    debug_init();
#else
#ifdef HAVE_SERIAL
    serial_setup();
#endif
#endif

#if CONFIG_RTC
    rtc_init();
#endif
    X5_DIAG_MARK(0x1f);

    adc_init();
    X5_DIAG_MARK(0x20);

#ifdef FIIO_X5_USB_AUDIO_BRINGUP
    /* USB Audio's connection setup and fast completion path require the DSP,
     * mixer, PCM sink, AIC, and codec to be initialized before enumeration. */
    pcm_init();
    pcm_postinit();
#ifdef FIIO_X5_LOCAL_TONE_DIAGNOSTIC
    x5_play_local_tone();
#endif
    dsp_init();
#endif

    usb_init();
    X5_DIAG_MARK(0x21);
#ifdef FIIO_X5_USB_AUDIO_BRINGUP
    usb_start_monitoring();
    X5_DIAG_MARK(0x22);
#ifdef FIIO_X5_USB_SERIAL_DIAGNOSTICS
    sleep(3 * HZ);
    logf("x5 serial diagnostics ready");
#endif
#if defined(FIIO_X5_LCD_HYBRID_PIO) && \
    defined(FIIO_X5_LCD_FAST_PIO_AUTOSTART)
    fiiox5_lcd_enable_fast_pio();
#endif
#ifdef FIIO_X5_LCD_LIVE_DIAGNOSTIC
    sleep(10 * HZ);
    for (unsigned int step = 1; step <= 10; ++step)
    {
        fiiox5_lcd_diag_step(step);
#ifdef FIIO_X5_LCD_TRACE_RETURN
        sleep(HZ);
#else
        sleep(5 * HZ);
#endif
    }
#ifdef FIIO_X5_LCD_TRACE_RETURN
    ((void (*)(void))0x82000000)();
    while (1)
        sleep(HZ);
#endif
#endif
#ifdef FIIO_X5_USB_STATE_TRACE
    x5_init_usb_audio_trace();
    for (unsigned int i = 0; i < X5_USB_AUDIO_TRACE_RECORDS; ++i)
    {
        sleep(HZ);
        x5_capture_usb_audio_state(i);
    }
#ifdef FIIO_X5_USB_AUDIO_SOAK
    while (1)
        sleep(HZ);
#else
    ((void (*)(void))0x82000000)();
    while (1)
        sleep(HZ);
#endif
#elif !defined(FIIO_X5_DIAGNOSTICS) && !defined(FIIO_X5_FULL_FIRMWARE)
    /* The USB-DAC image has no filesystem and deliberately stops board
     * bring-up here. Kernel and USB threads continue to run while main sleeps. */
    while (1)
        sleep(HZ);
#endif
#endif
#if defined(FIIO_X5_USB_AUDIO_BRINGUP) && defined(FIIO_X5_FULL_FIRMWARE)
    filesystem_init();
    X5_DIAG_MARK(0x22f);
#endif
#if CONFIG_USBOTG == USBOTG_ISP1362
    isp1362_init();
#elif CONFIG_USBOTG == USBOTG_M5636
    m5636_init();
#endif

    backlight_init();
    X5_DIAG_MARK(0x23);

    button_init();
    X5_DIAG_MARK(0x24);

    /* Don't initialize power management here if it could incorrectly
     * measure battery voltage, and it's not needed for charging. */
#if !defined(NEED_ATA_POWER_BATT_MEASURE) || \
    (CONFIG_CHARGING > CHARGING_MONITOR)
    powermgmt_init();
#endif
    X5_DIAG_MARK(0x25);

#if CONFIG_TUNER
    radio_init();
#endif

#ifdef HAVE_HARDWARE_CLICK
    piezo_init();
#endif

    /* Keep the order of this 3 (viewportmanager handles statusbars)
     * Must be done before any code uses the multi-screen API */
    CHART(">gui_syncstatusbar_init");
    gui_syncstatusbar_init(&statusbars);
    X5_DIAG_MARK(0x26);
    CHART("<gui_syncstatusbar_init");
    CHART(">sb_skin_init");
    sb_skin_init();
    X5_DIAG_MARK(0x27);
    CHART("<sb_skin_init");
    CHART(">gui_sync_wps_init");
    gui_sync_skin_init();
    X5_DIAG_MARK(0x28);
    CHART("<gui_sync_wps_init");
    CHART(">viewportmanager_init");
    viewportmanager_init();
    X5_DIAG_MARK(0x29);
    CHART("<viewportmanager_init");

    CHART(">storage_init");
    rc = storage_init();
    X5_DIAG_MARK(0x2a);
    CHART("<storage_init");
    if(rc)
    {
        lcd_clear_display();
        lcd_putsf(0, 1, "ATA error: %d", rc);
        lcd_puts(0, 3, "Press button to debug");
        lcd_update();
        while(!(button_get(true) & BUTTON_REL)); /* DO NOT CHANGE TO ACTION SYSTEM */
        dbg_ports();
        panicf("ata: %d", rc);
    }

#if defined(NEED_ATA_POWER_BATT_MEASURE) && \
    (CONFIG_CHARGING <= CHARGING_MONITOR)
    /* After storage_init(), ATA power must be on, so battery voltage
     * can be measured. Initialize power management if it was delayed. */
    powermgmt_init();
#endif
#ifdef HAVE_EEPROM_SETTINGS
    CHART(">eeprom_settings_init");
    eeprom_settings_init();
    CHART("<eeprom_settings_init");
#endif

#ifndef HAVE_USBSTACK
    usb_start_monitoring();
    while (usb_detect() == USB_INSERTED)
    {
#ifdef HAVE_EEPROM_SETTINGS
        firmware_settings.disk_clean = false;
#endif
        /* enter USB mode early, before trying to mount */
        if (button_get_w_tmo(HZ/10) == SYS_USB_CONNECTED)
#if (CONFIG_STORAGE & STORAGE_MMC)
            if (!mmc_touched() ||
                (mmc_remove_request() == SYS_HOTSWAP_EXTRACTED))
#endif
            {
                gui_usb_screen_run(true, button_get_data());
                mounted = true; /* mounting done @ end of USB mode */
            }
#ifdef HAVE_USB_POWER
        /* if there is no host or user requested no USB, skip this */
        if (usb_powered_only())
            break;
#endif
    }
#endif

    if (!mounted)
    {
        CHART(">disk_mount_all");
        rc = disk_mount_all();
        X5_DIAG_MARK(0x2b);
        CHART("<disk_mount_all");
        if (rc<=0)
        {
            int line=0;
#ifdef FIIO_X5_USB_SERIAL_DIAGNOSTICS
            logf("x5 mount rc=%d", rc);
            for (int drive = 0; drive < NUM_DRIVES; ++drive)
            {
                struct storage_info info;
                storage_get_info(drive, &info);
                logf("x5 drive=%d present=%d sectors=%llu sector_size=%u",
                     drive, storage_present(drive),
                     (unsigned long long)info.num_sectors, info.sector_size);
            }
#endif
            lcd_clear_display();
            lcd_putsf(0, line++, "No partition found (%d).", rc);
#ifndef USB_NONE
            lcd_puts(0, line++, "Insert USB cable");
            lcd_puts(0, line++, "and fix it.");
#elif !defined(DEBUG) && !(CONFIG_STORAGE & STORAGE_RAMDISK)
            lcd_puts(0, line++, "Rebooting in 5s");
#endif
            lcd_puts(0, line++, rbversion);

#ifdef STORAGE_GET_INFO
            struct storage_info sinfo;
            storage_get_info(0, &sinfo);
#ifdef MAX_PHYS_SECTOR_SIZE
            lcd_putsf(0, line++, "id: '%s' s:%u*%u", sinfo.product, sinfo.sector_size, sinfo.phys_sector_mult);
#else
            lcd_putsf(0, line++, "id: '%s' s:%u", sinfo.product, sinfo.sector_size);
#endif
#endif
            struct partinfo pinfo;
            for (int i = 0 ; i < NUM_VOLUMES ; i++) {
                disk_partinfo(i, &pinfo);
                if (pinfo.type)
                    lcd_putsf(0, line++, "P%d T%02x S%llx",
                              i, pinfo.type, (unsigned long long)pinfo.size);
            }
            lcd_update();

#ifdef FIIO_X5_ALLOW_NO_STORAGE
            lcd_puts(0, line++, "Continuing without storage");
            lcd_update();
            logf("x5 continuing without a mounted volume");
            sleep(HZ);
            goto x5_mount_done;
#endif

#if defined(FIIO_X5_HOLD_DIAGNOSTIC_SCREEN) && \
    !defined(FIIO_X5_ALLOW_NO_STORAGE)
            /* RAM-only bring-up: preserve the mount report for inspection. */
            while (1)
                sleep(HZ);
#endif

#if defined(MAX_VIRT_SECTOR_SIZE) && defined(DEFAULT_VIRT_SECTOR_SIZE)
#ifdef HAVE_MULTIDRIVE
            for (int i = 0 ; i < NUM_DRIVES ; i++)
#endif
                disk_set_sector_multiplier(IF_MD(i,) DEFAULT_VIRT_SECTOR_SIZE/SECTOR_SIZE);
#endif

#ifndef USB_NONE
            usb_start_monitoring();
            while(button_get(true) != SYS_USB_CONNECTED) {};
            gui_usb_screen_run(true, button_get_data());
#elif !defined(DEBUG) && !(CONFIG_STORAGE & STORAGE_RAMDISK)
            sleep(HZ*5);
#endif

#if !defined(DEBUG) && !(CONFIG_STORAGE & STORAGE_RAMDISK)
            system_reboot();
#else
            rc = disk_mount_all();
            if (rc <= 0) {
                lcd_putsf(0, 4, "Error mounting: %08x", rc);
                lcd_update();
                sleep(HZ*5);
                system_reboot();
            }
#endif
        }
    }

#ifdef FIIO_X5_ALLOW_NO_STORAGE
x5_mount_done:
    ;
#endif

#ifndef FIIO_X5_USB_AUDIO_BRINGUP
    pcm_init();
    X5_DIAG_MARK(0x2c);
    dsp_init();
    X5_DIAG_MARK(0x2d);
#endif

    CHART(">settings_load");
    settings_load();
    X5_DIAG_MARK(0x2e);
    CHART("<settings_load");

#ifdef FIIO_X5_USB_MODE_SELECTOR
    if (x5_begin_boot_health())
        global_settings.usb_mode = USB_MODE_DEBUG;
#endif

#if defined(BUTTON_REC) || \
    (CONFIG_KEYPAD == GIGABEAT_PAD) || \
    (CONFIG_KEYPAD == IPOD_4G_PAD) || \
    (CONFIG_KEYPAD == IRIVER_H10_PAD)
    if (global_settings.clear_settings_on_hold &&
#ifdef SETTINGS_RESET
    /* Reset settings if holding the reset button. (Rec on Archos,
       A on Gigabeat) */
    ((button_status() & SETTINGS_RESET) == SETTINGS_RESET))
#else
    /* Reset settings if the hold button is turned on */
    (button_hold()))
#endif
    {
        splash(HZ*2, str(LANG_RESET_DONE_CLEAR));
        settings_reset();
    }
#endif
    CHART(">init_battery_tables");
    init_battery_tables();
    CHART("<init_battery_tables");
#ifdef HAVE_DIRCACHE
    CHART(">init_dircache(true)");
    rc = init_dircache(true);
    CHART("<init_dircache(true)");
#ifdef HAVE_TAGCACHE
    if (rc < 0)
        tagcache_remove_statefile();
#endif /* HAVE_TAGCACHE */
#endif /* HAVE_DIRCACHE */

    CHART(">settings_apply(true)");
    settings_apply(true);
    X5_DIAG_MARK(0x2f);
    CHART("<settings_apply(true)");
#ifdef HAVE_DIRCACHE
    CHART(">init_dircache(false)");
    init_dircache(false);
    CHART("<init_dircache(false)");
#endif
#ifdef HAVE_TAGCACHE
    CHART(">init_tagcache");
    init_tagcache();
    CHART("<init_tagcache");
#endif

#ifdef HAVE_EEPROM_SETTINGS
    if (firmware_settings.initialized)
    {
        /* In case we crash. */
        firmware_settings.disk_clean = false;
        CHART(">eeprom_settings_store");
        eeprom_settings_store();
        CHART("<eeprom_settings_store");
    }
#endif
    playlist_init();
    X5_DIAG_MARK(0x30);
    tree_mem_init();
    X5_DIAG_MARK(0x31);
    filetype_init();
    X5_DIAG_MARK(0x32);

    shortcuts_init();
    X5_DIAG_MARK(0x33);

    CHART(">audio_init");
    audio_init();
    X5_DIAG_MARK(0x34);
    CHART("<audio_init");
    talk_announce_voice_invalid(); /* notify user w/ voice prompt if voice file invalid */

#ifdef HAVE_WIFI
    wifi_init();
#endif

    /* runtime database has to be initialized after audio_init() */
    cpu_boost(false);

#if CONFIG_CHARGING
    car_adapter_mode_init();
#endif
#ifdef IPOD_ACCESSORY_PROTOCOL
    iap_setup(global_settings.serial_bitrate);
#endif
#ifdef HAVE_ACCESSORY_SUPPLY
    accessory_supply_set(global_settings.accessory_supply);
#endif
#ifdef HAVE_LINEOUT_POWEROFF
    lineout_set(global_settings.lineout_active);
#endif
#ifdef HAVE_HOTSWAP_STORAGE_AS_MAIN
    CHART("<check_bootfile(false)");
    check_bootfile(false); /* remember write time and filesize */
    CHART(">check_bootfile(false)");
#endif
    CHART("<settings_apply_skins");
    settings_apply_skins();
    X5_DIAG_MARK(0x35);
    CHART(">settings_apply_skins");
}

#ifdef CPU_PP
void cop_main(void) MAIN_NORETURN_ATTR;
void cop_main(void)
{
/* This is the entry point for the coprocessor
   Anyone not running an upgraded bootloader will never reach this point,
   so it should not be assumed that the coprocessor be usable even on
   platforms which support it.

   A kernel thread is initially setup on the coprocessor and immediately
   destroyed for purposes of continuity. The cop sits idle until at least
   one thread exists on it. */

#if NUM_CORES > 1
    system_init();
    kernel_init();
    /* This should never be reached */
#endif
    while(1) {
        sleep_core(COP);
    }
}
#endif /* CPU_PP */

#endif /* CONFIG_PLATFORM & PLATFORM_HOSTED */
