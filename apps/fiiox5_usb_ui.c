/***************************************************************************
 * USB mode presentation for the first-generation FiiO X5.
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY
 * KIND, either express or implied.
 ****************************************************************************/

#include "config.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "string-extra.h"
#include "action.h"
#include "backlight.h"
#include "dir.h"
#include "disk.h"
#include "file.h"
#include "font.h"
#include "kernel.h"
#include "lcd.h"
#include "misc.h"
#include "pathfuncs.h"
#include "settings.h"
#include "timefuncs.h"
#include "usb-fiio_x5.h"
#include "usb.h"
#include "usb_drv.h"
#include "usbstack/usb_audio.h"
#ifdef FIIO_X5_USB_HID_LINK
#include "usbstack/usb_hid.h"
#endif

#define DASH_BG        LCD_RGBPACK(10, 13, 16)
#define DASH_PANEL     LCD_RGBPACK(24, 29, 34)
#define DASH_TEXT      LCD_RGBPACK(238, 242, 244)
#define DASH_MUTED     LCD_RGBPACK(138, 145, 150)
#define DASH_GREEN     LCD_RGBPACK(52, 211, 153)
#define DASH_CYAN      LCD_RGBPACK(34, 211, 238)
#define DASH_AMBER     LCD_RGBPACK(251, 191, 36)
#define DASH_RED       LCD_RGBPACK(248, 80, 73)

#define METER_X 34
#define METER_W (LCD_WIDTH - 68)
#define METER_H 34
#define METER_SEGMENTS 25
#define METER_GAP 3

extern void fiiox5_lcd_perf_state(uint32_t *state);

#ifdef FIIO_X5_USB_RECORDING
#define USB_REC_FOLDER          "Recordings"
#define USB_REC_BUFFER_SIZE     (32 * 1024)
#define USB_REC_WAV_LIMIT       0xffff0000u
#define USB_REC_EVENT_START     1
#define USB_REC_EVENT_STOP      2

enum usb_recorder_state
{
    USB_REC_OFF = 0,
    USB_REC_STARTING,
    USB_REC_ACTIVE,
    USB_REC_STOPPING,
    USB_REC_SAVED,
    USB_REC_ERROR,
};

struct usb_recorder_snapshot
{
    enum usb_recorder_state state;
    uint32_t data_bytes;
    uint32_t dropped_bytes;
    unsigned long frequency;
    int error;
    char filename[MAX_PATH];
};

static struct event_queue usb_recorder_queue;
static struct mutex usb_recorder_mutex;
static long usb_recorder_stack[(DEFAULT_STACK_SIZE + 0x1000) / sizeof(long)];
static unsigned char usb_recorder_buffer[USB_REC_BUFFER_SIZE];
static struct usb_recorder_snapshot usb_recorder_status;
static bool usb_recorder_ready;
static bool usb_recorder_storage_locked;

static void usb_recorder_publish_locked(enum usb_recorder_state state,
                                        uint32_t bytes,
                                        unsigned long frequency,
                                        int error, const char *filename)
{
    usb_recorder_status.state = state;
    usb_recorder_status.data_bytes = bytes;
    usb_recorder_status.dropped_bytes =
        usb_audio_record_dropped_bytes();
    usb_recorder_status.frequency = frequency;
    usb_recorder_status.error = error;
    if (filename != NULL)
        strlcpy(usb_recorder_status.filename, filename,
                sizeof(usb_recorder_status.filename));
}

static void usb_recorder_publish(enum usb_recorder_state state,
                                 uint32_t bytes, unsigned long frequency,
                                 int error, const char *filename)
{
    mutex_lock(&usb_recorder_mutex);
    usb_recorder_publish_locked(state, bytes, frequency, error, filename);
    mutex_unlock(&usb_recorder_mutex);
}

static void usb_recorder_get_status(struct usb_recorder_snapshot *status)
{
    mutex_lock(&usb_recorder_mutex);
    *status = usb_recorder_status;
    mutex_unlock(&usb_recorder_mutex);
}

static void put_le16(unsigned char *dst, uint16_t value)
{
    dst[0] = value;
    dst[1] = value >> 8;
}

static void put_le32(unsigned char *dst, uint32_t value)
{
    dst[0] = value;
    dst[1] = value >> 8;
    dst[2] = value >> 16;
    dst[3] = value >> 24;
}

static void make_wav_header(unsigned char *header, uint32_t data_bytes,
                            unsigned long frequency)
{
    memset(header, 0, 44);
    memcpy(&header[0], "RIFF", 4);
    put_le32(&header[4], 36 + data_bytes);
    memcpy(&header[8], "WAVEfmt ", 8);
    put_le32(&header[16], 16);
    put_le16(&header[20], 1);
    put_le16(&header[22], 2);
    put_le32(&header[24], frequency);
    put_le32(&header[28], frequency * 4);
    put_le16(&header[32], 4);
    put_le16(&header[34], 16);
    memcpy(&header[36], "data", 4);
    put_le32(&header[40], data_bytes);
}

static bool write_all(int fd, const void *buffer, size_t size)
{
    const unsigned char *data = buffer;

    while (size > 0)
    {
        ssize_t written = write(fd, data, size);
        if (written <= 0)
            return false;
        data += written;
        size -= written;
    }
    return true;
}

static bool usb_recorder_find_directory(char *directory,
                                        size_t directory_size)
{
#ifdef HAVE_MULTIVOLUME
    char volume_root[VOL_MAX_LEN + 2];

    for (int pass = 0; pass < 2; ++pass)
    {
        for (int volume = 0; volume < NUM_VOLUMES; ++volume)
        {
            if (!volume_ismounted(volume))
                continue;
            make_volume_root(volume, volume_root);
            snprintf(directory, directory_size, "%s/%s",
                     volume_root, USB_REC_FOLDER);
            return true;
        }

        /* Files mode owns an unmounted card. If its teardown has not restored
         * the local namespace, a DAC recording request is a safe point to do
         * that synchronously from this background thread. */
        disk_mount_all();
    }
    errno = ENODEV;
    return false;
#else
    strlcpy(directory, "/" USB_REC_FOLDER, directory_size);
    return true;
#endif
}

static bool usb_recorder_make_filename(char *path, size_t path_size)
{
    struct tm now = *get_time();
    char directory[MAX_PATH];
    char stem[48];

    if (!usb_recorder_find_directory(directory, sizeof(directory)))
        return false;
    if (!dir_exists(directory) && mkdir(directory) < 0)
        return false;

#if CONFIG_RTC
    if (valid_time(&now))
    {
        snprintf(stem, sizeof(stem), "USB-%04d%02d%02d-%02d%02d%02d",
                 now.tm_year + 1900, now.tm_mon + 1, now.tm_mday,
                 now.tm_hour, now.tm_min, now.tm_sec);
    }
    else
#endif
    {
        snprintf(stem, sizeof(stem), "USB-%08lx",
                 (unsigned long)current_tick);
    }

    snprintf(path, path_size, "%s/%s.wav", directory, stem);
    for (int suffix = 1; file_exists(path) && suffix < 100; ++suffix)
        snprintf(path, path_size, "%s/%s-%02d.wav",
                 directory, stem, suffix);

    return !file_exists(path);
}

static bool usb_recorder_drain(int fd, uint32_t *data_bytes)
{
    size_t amount;

    while ((amount = usb_audio_record_read(usb_recorder_buffer,
                                            sizeof(usb_recorder_buffer))) > 0)
    {
        if (*data_bytes > USB_REC_WAV_LIMIT - amount ||
            !write_all(fd, usb_recorder_buffer, amount))
            return false;
        *data_bytes += amount;
    }
    return true;
}

static bool usb_recorder_finalize(int fd, uint32_t data_bytes,
                                  unsigned long frequency)
{
    unsigned char header[44];
    bool ok;

    make_wav_header(header, data_bytes, frequency);
    ok = lseek(fd, 0, SEEK_SET) == 0 && write_all(fd, header, sizeof(header));
    if (ok)
        ok = fsync(fd) == 0;
    if (close(fd) < 0)
        ok = false;
    return ok;
}

static bool usb_recorder_stop_and_finalize(int *fd, uint32_t *data_bytes,
                                           unsigned long frequency,
                                           int *error)
{
    bool ok;
    int saved_errno = 0;

    usb_audio_record_stop();
    ok = usb_recorder_drain(*fd, data_bytes);
    if (!ok)
        saved_errno = errno ? errno : EIO;

    if (!usb_recorder_finalize(*fd, *data_bytes, frequency))
    {
        if (saved_errno == 0)
            saved_errno = errno ? errno : EIO;
        ok = false;
    }

    *fd = -1;
    *error = saved_errno;
    return ok;
}

static void usb_recorder_thread(void)
{
    int fd = -1;
    uint32_t data_bytes = 0;
    unsigned long frequency = 0;
    char filename[MAX_PATH] = "";
    bool active = false;

    while (true)
    {
        struct queue_event event;
        queue_wait_w_tmo(&usb_recorder_queue, &event,
                         active ? MAX(1, HZ / 20) : TIMEOUT_BLOCK);

        if (event.id == SYS_USB_CONNECTED)
        {
            /* Serialize the published recorder state and its private queue
             * post against Files. If CONNECT was queued first, cancel a
             * STARTING/STOPPING command which the disconnect wait will eat. */
            mutex_lock(&usb_recorder_mutex);
            usb_recorder_storage_locked = true;
            if (!active &&
                (usb_recorder_status.state == USB_REC_STARTING ||
                 usb_recorder_status.state == USB_REC_STOPPING))
                usb_recorder_publish_locked(USB_REC_ERROR,
                                            usb_recorder_status.data_bytes,
                                            usb_recorder_status.frequency,
                                            EBUSY, NULL);
            mutex_unlock(&usb_recorder_mutex);

            if (active)
            {
                int saved_errno;
                bool ok = usb_recorder_stop_and_finalize(&fd, &data_bytes,
                                                          frequency,
                                                          &saved_errno);
                active = false;
                usb_recorder_publish(ok ? USB_REC_SAVED : USB_REC_ERROR,
                                     data_bytes, frequency,
                                     saved_errno, filename);
            }

            /* This broadcast queue is counted by exclusive-storage setup.
             * Release every disk handle before acknowledging the exact
             * request, then consume no recorder command until Files exits. */
            usb_acknowledge(SYS_USB_CONNECTED_ACK, event.data);
            usb_wait_for_disconnect(&usb_recorder_queue);

            mutex_lock(&usb_recorder_mutex);
            usb_recorder_storage_locked = false;
            mutex_unlock(&usb_recorder_mutex);
            continue;
        }

        if (event.id == USB_REC_EVENT_START && !active)
        {
            unsigned char header[44];
            int saved_errno;

            frequency = event.data;
            data_bytes = 0;
            filename[0] = '\0';
            if (!usb_recorder_make_filename(filename, sizeof(filename)))
            {
                usb_recorder_publish(USB_REC_ERROR, 0, frequency,
                                     errno ? errno : EIO, filename);
                continue;
            }

            fd = open(filename, O_CREAT | O_TRUNC | O_WRONLY, 0666);
            if (fd < 0)
            {
                usb_recorder_publish(USB_REC_ERROR, 0, frequency,
                                     errno ? errno : EIO, filename);
                continue;
            }

            make_wav_header(header, 0, frequency);
            if (!write_all(fd, header, sizeof(header)))
            {
                saved_errno = errno ? errno : EIO;
                close(fd);
                fd = -1;
                usb_recorder_publish(USB_REC_ERROR, 0, frequency,
                                     saved_errno, filename);
                continue;
            }

            if (!usb_audio_record_start(frequency))
            {
                /* SET_CUR won the serialized race while this file was being
                 * prepared. Remove the empty stale-rate file and retry using
                 * the now-current rate before capture can be enabled. */
                close(fd);
                fd = -1;
                remove(filename);
                frequency = usb_audio_get_playback_sampling_frequency();
                usb_recorder_publish(USB_REC_ERROR, 0, frequency, EAGAIN,
                                     "");
                continue;
            }
            active = true;
            usb_recorder_publish(USB_REC_ACTIVE, 0, frequency, 0, filename);
        }

        if (active && event.id != USB_REC_EVENT_STOP &&
            !usb_recorder_drain(fd, &data_bytes))
        {
            int saved_errno = errno ? errno : EIO;
            usb_audio_record_stop();
            usb_recorder_drain(fd, &data_bytes);
            usb_recorder_finalize(fd, data_bytes, frequency);
            fd = -1;
            active = false;
            usb_recorder_publish(USB_REC_ERROR, data_bytes, frequency,
                                 saved_errno, filename);
            continue;
        }

        if (active && event.id == USB_REC_EVENT_STOP)
        {
            int saved_errno;
            bool ok = usb_recorder_stop_and_finalize(&fd, &data_bytes,
                                                      frequency,
                                                      &saved_errno);
            active = false;
            usb_recorder_publish(ok ? USB_REC_SAVED : USB_REC_ERROR,
                                 data_bytes, frequency,
                                 saved_errno, filename);
        }
        else if (active)
        {
            usb_recorder_publish(USB_REC_ACTIVE, data_bytes, frequency,
                                 0, filename);
        }
    }
}

static void usb_recorder_init(void)
{
    if (usb_recorder_ready)
        return;

    mutex_init(&usb_recorder_mutex);
    queue_init(&usb_recorder_queue, true);
    memset(&usb_recorder_status, 0, sizeof(usb_recorder_status));
    if (create_thread(usb_recorder_thread, usb_recorder_stack,
                      sizeof(usb_recorder_stack), 0, "usb recorder"
                      IF_PRIO(, PRIORITY_BACKGROUND) IF_COP(, CPU)) != 0)
        usb_recorder_ready = true;
}

static bool usb_recorder_start(unsigned long frequency)
{
    bool accepted = false;

    if (!usb_recorder_ready || frequency == 0)
        return false;

    mutex_lock(&usb_recorder_mutex);
    if (!usb_recorder_storage_locked &&
        usb_recorder_status.state != USB_REC_STARTING &&
        usb_recorder_status.state != USB_REC_ACTIVE &&
        usb_recorder_status.state != USB_REC_STOPPING)
    {
        usb_recorder_publish_locked(USB_REC_STARTING, 0, frequency, 0, "");
        queue_post(&usb_recorder_queue, USB_REC_EVENT_START, frequency);
        accepted = true;
    }
    mutex_unlock(&usb_recorder_mutex);
    return accepted;
}

static void usb_recorder_stop(void)
{
    mutex_lock(&usb_recorder_mutex);
    if (!usb_recorder_storage_locked &&
        (usb_recorder_status.state == USB_REC_STARTING ||
         usb_recorder_status.state == USB_REC_ACTIVE))
    {
        usb_recorder_publish_locked(USB_REC_STOPPING,
                                    usb_recorder_status.data_bytes,
                                    usb_recorder_status.frequency, 0,
                                    usb_recorder_status.filename);
        queue_post(&usb_recorder_queue, USB_REC_EVENT_STOP, 0);
    }
    mutex_unlock(&usb_recorder_mutex);
}

static void usb_recorder_stop_and_wait(void)
{
    struct usb_recorder_snapshot status;
    usb_recorder_stop();
    for (int i = 0; i < 2 * HZ; ++i)
    {
        usb_recorder_get_status(&status);
        if (status.state != USB_REC_STARTING &&
            status.state != USB_REC_ACTIVE &&
            status.state != USB_REC_STOPPING)
            break;
        sleep(1);
    }
}
#endif

static const uint16_t meter_thresholds[METER_SEGMENTS] = {
    130, 164, 207, 260, 328, 413, 519, 654, 823, 1036,
    1304, 1642, 2068, 2604, 3277, 4125, 5193, 6538, 8231, 10362,
    13045, 16422, 20675, 26028, 32767,
};

const char *fiiox5_usb_mode_name(int mode)
{
    switch (mode)
    {
    case USB_MODE_MASS_STORAGE:
        return "Files";
    case USB_MODE_CHARGE:
        return "Charging";
    case USB_MODE_DEBUG:
        return "Dev";
    case USB_MODE_DAC:
        return "DAC";
    default:
        return "Unknown";
    }
}

static int peak_segments(uint16_t peak)
{
    int count = 0;
    while (count < METER_SEGMENTS && peak >= meter_thresholds[count])
        ++count;
    return count;
}

static int meter_segment_width(void)
{
    return (METER_W - (METER_SEGMENTS - 1) * METER_GAP) / METER_SEGMENTS;
}

static fb_data meter_colour(int segment)
{
    if (segment >= METER_SEGMENTS - 2)
        return DASH_RED;
    if (segment >= METER_SEGMENTS - 6)
        return DASH_AMBER;
    if (segment >= METER_SEGMENTS / 2)
        return DASH_CYAN;
    return DASH_GREEN;
}

static void draw_meter_segment(int y, int segment, bool lit)
{
    int segment_w = meter_segment_width();
    lcd_set_foreground(lit ? meter_colour(segment) : DASH_PANEL);
    lcd_fillrect(METER_X + segment * (segment_w + METER_GAP), y,
                 segment_w, METER_H);
}

static void draw_meter_static(int y, const char *channel)
{
    lcd_set_foreground(DASH_TEXT);
    lcd_putsxy(8, y + 9, (const unsigned char *)channel);

    for (int i = 0; i < METER_SEGMENTS; ++i)
        draw_meter_segment(y, i, false);
}

static void update_meter(int y, int old_level, int new_level)
{
    if (old_level == new_level)
        return;

    int first = MIN(old_level, new_level);
    int last = MAX(old_level, new_level);
    int segment_w = meter_segment_width();

    for (int i = first; i < last; ++i)
        draw_meter_segment(y, i, i < new_level);

    int x = METER_X + first * (segment_w + METER_GAP);
    int width = (last - first) * (segment_w + METER_GAP) - METER_GAP;
    lcd_update_rect(x, y, width, METER_H);
}

static void draw_dashboard_static(void)
{
    lcd_set_viewport(NULL);
    lcd_setfont(FONT_UI);
    lcd_set_drawmode(DRMODE_SOLID);
    lcd_set_background(DASH_BG);
    lcd_set_foreground(DASH_TEXT);
    lcd_clear_display();

    lcd_putsxy(24, 20, (const unsigned char *)"USB DAC");
    lcd_set_foreground(DASH_PANEL);
    lcd_fillrect(24, 55, LCD_WIDTH - 48, 2);
    lcd_fillrect(24, 236, LCD_WIDTH - 48, 2);
    lcd_fillrect(24, 318, LCD_WIDTH - 48, 2);
    draw_meter_static(82, "L");
    draw_meter_static(158, "R");
    lcd_update();
}

static void clear_status_rect(int x, int y, int width, int height)
{
    lcd_set_foreground(DASH_BG);
    lcd_fillrect(x, y, width, height);
    lcd_set_background(DASH_BG);
}

static void draw_lcd_performance(void)
{
    uint32_t state[8];
    char line[24];

    fiiox5_lcd_perf_state(state);
    clear_status_rect(112, 12, 105, 36);
    lcd_set_foreground(DASH_CYAN);
    snprintf(line, sizeof(line), "PRES/s %lu",
             (unsigned long)state[1]);
    lcd_putsxy(116, 20, (const unsigned char *)line);
    lcd_update_rect(112, 12, 105, 36);
}

static void draw_stream_state(bool streaming)
{
    lcd_set_foreground(streaming ? DASH_GREEN : DASH_MUTED);
    lcd_fillrect(225, 12, 151, 36);
    lcd_set_background(streaming ? DASH_GREEN : DASH_MUTED);
    lcd_set_foreground(DASH_BG);
    lcd_putsxy(240, 20,
               (const unsigned char *)(streaming ? "STREAMING" : "IDLE"));
    lcd_set_background(DASH_BG);
    lcd_update_rect(225, 12, 151, 36);
}

static void draw_format(unsigned long frequency, bool async)
{
    char line[48];
    clear_status_rect(20, 248, LCD_WIDTH - 40, 26);
    lcd_set_foreground(DASH_TEXT);
    snprintf(line, sizeof(line), "%lu.%lu kHz   16-bit   %s%s",
             frequency / 1000, (frequency % 1000) / 100,
             global_settings.fiiox5_pure_dac ? "PURE" : "DSP",
             async ? "   ASYNC" : "");
    lcd_putsxy(24, 254, (const unsigned char *)line);
    lcd_update_rect(20, 248, LCD_WIDTH - 40, 26);
}

static void draw_volume(int volume, bool muted)
{
    char line[24];
    clear_status_rect(20, 276, 175, 30);
    lcd_set_foreground(muted ? DASH_MUTED : DASH_TEXT);
    snprintf(line, sizeof(line), "%s %d dB", muted ? "MUTE" : "VOL", volume);
    lcd_putsxy(24, 282, (const unsigned char *)line);
    lcd_update_rect(20, 276, 175, 30);
}

#ifdef FIIO_X5_USB_HID_LINK
static void draw_x5_link_metadata(const struct x5_link_metadata *metadata,
                                  bool valid)
{
    const char *title = "X5 Link: waiting for host";
    const char *detail = "PLAY/NEXT/PREV control source";

    if (valid)
    {
        if (metadata->title[0] != '\0')
            title = metadata->title;
        else if (metadata->filename[0] != '\0')
            title = metadata->filename;
        else
            title = "Untitled source track";

        if (metadata->artist[0] != '\0')
            detail = metadata->artist;
        else if (metadata->album[0] != '\0')
            detail = metadata->album;
        else if (metadata->source[0] != '\0')
            detail = metadata->source;
        else
            detail = "Metadata connected";
    }

    clear_status_rect(20, 58, LCD_WIDTH - 40, 20);
    lcd_set_foreground(valid ? DASH_TEXT : DASH_MUTED);
    lcd_putsxy(24, 58, (const unsigned char *)title);
    lcd_update_rect(20, 58, LCD_WIDTH - 40, 20);

    clear_status_rect(20, 204, LCD_WIDTH - 40, 24);
    lcd_set_foreground(valid ? DASH_CYAN : DASH_MUTED);
    lcd_putsxy(24, 206, (const unsigned char *)detail);
    lcd_update_rect(20, 204, LCD_WIDTH - 40, 24);
}
#endif

static void draw_buffer(int queued)
{
    char line[24];
    clear_status_rect(200, 276, 180, 30);
    lcd_set_foreground(DASH_TEXT);
    snprintf(line, sizeof(line), "BUF %d/%d", queued,
             usb_audio_get_buffer_capacity());
    lcd_putsxy(204, 282, (const unsigned char *)line);
    lcd_update_rect(200, 276, 180, 30);
}

#ifndef FIIO_X5_USB_RECORDING
static void draw_health(const struct usb_audio_debug_snapshot *s)
{
    char line[48];
    clear_status_rect(20, 326, LCD_WIDTH - 40, 26);
    lcd_set_foreground((s->frames_dropped || s->underflow || s->overflow) ?
                       DASH_RED : DASH_MUTED);
    snprintf(line, sizeof(line), "RX %lu KiB   DROP %lu   U%lu O%lu",
             (unsigned long)s->bytes_received / 1024,
             (unsigned long)s->frames_dropped,
             (unsigned long)s->underflow, (unsigned long)s->overflow);
    lcd_putsxy(24, 330, (const unsigned char *)line);
    lcd_update_rect(20, 326, LCD_WIDTH - 40, 26);
}
#endif

#ifdef FIIO_X5_USB_RECORDING
/* Since the stream started. LOST: packets missing while the buffer still had
 * audio. BREAKS: the host sent nothing until the buffer was empty; some players
 * do that when they change tracks. */
static void draw_recording_status(bool armed,
                                  const struct usb_recorder_snapshot *status,
                                  uint32_t lost, uint32_t breaks,
                                  uint32_t stream_seconds,
                                  uint32_t resets, uint32_t setups)
{
    char line[56];
    uint32_t seconds = 0;
    uint32_t size_tenths = 0;
    fb_data colour = DASH_MUTED;

    if (status->frequency != 0)
        seconds = status->data_bytes / (status->frequency * 4);
    size_tenths = (uint32_t)(((uint64_t)status->data_bytes * 10) /
                            (1024 * 1024));

    clear_status_rect(20, 326, LCD_WIDTH - 40, 26);
    if (armed)
    {
        colour = DASH_AMBER;
        snprintf(line, sizeof(line), "ARMED   waiting for audio");
    }
    else
    {
        switch (status->state)
        {
        case USB_REC_STARTING:
            colour = DASH_AMBER;
            snprintf(line, sizeof(line), "REC   opening SD file");
            break;
        case USB_REC_ACTIVE:
            colour = DASH_RED;
            snprintf(line, sizeof(line), "REC  %02lu:%02lu   %lu.%lu MiB   DROP %lu",
                     (unsigned long)(seconds / 60),
                     (unsigned long)(seconds % 60),
                     (unsigned long)(size_tenths / 10),
                     (unsigned long)(size_tenths % 10),
                     (unsigned long)status->dropped_bytes);
            break;
        case USB_REC_STOPPING:
            colour = DASH_AMBER;
            snprintf(line, sizeof(line), "SAVING  %02lu:%02lu",
                     (unsigned long)(seconds / 60),
                     (unsigned long)(seconds % 60));
            break;
        case USB_REC_SAVED:
            colour = DASH_GREEN;
            snprintf(line, sizeof(line), "SAVED  %02lu:%02lu   /Recordings",
                     (unsigned long)(seconds / 60),
                     (unsigned long)(seconds % 60));
            break;
        case USB_REC_ERROR:
            colour = DASH_RED;
            snprintf(line, sizeof(line), "REC ERROR %d   check SD card",
                     status->error);
            break;
        default:
            if (stream_seconds == 0 && lost == 0 && breaks == 0)
            {
                /* Resets without requests: the host sees the player but
                 * cannot talk to it. */
                snprintf(line, sizeof(line), "USB %s   RESETS %lu   REQ %lu",
                         resets == 0 ? "waiting" :
                         usb_drv_port_speed() ? "high" : "full",
                         (unsigned long)resets, (unsigned long)setups);
                break;
            }
            if (lost != 0)
                colour = DASH_RED;
            snprintf(line, sizeof(line),
                     "LOST %lu   BREAKS %lu   in %lu:%02lu:%02lu",
                     (unsigned long)lost, (unsigned long)breaks,
                     (unsigned long)(stream_seconds / 3600),
                     (unsigned long)(stream_seconds / 60 % 60),
                     (unsigned long)(stream_seconds % 60));
            break;
        }
    }

    lcd_set_foreground(colour);
    lcd_fillrect(24, 334, 9, 9);
    lcd_putsxy(42, 330, (const unsigned char *)line);
    lcd_update_rect(20, 326, LCD_WIDTH - 40, 26);
}
#endif

int fiiox5_usb_dac_screen(void)
{
    int display_l = 0;
    int display_r = 0;
    int last_streaming = -1;
    unsigned long last_frequency = ~0ul;
    int last_async = -1;
    bool async = false;
    uint32_t last_feedback_packets = 0;
    int last_volume = 1;
    int last_muted = -1;
    int slow_status_divider = 0;
    bool done = false;
#ifdef FIIO_X5_USB_HID_LINK
    uint32_t last_metadata_generation = UINT32_MAX;
    int last_metadata_valid = -1;
#endif
#ifdef FIIO_X5_USB_RECORDING
    enum usb_recorder_state last_rec_state = -1;
    uint32_t last_rec_second = UINT32_MAX;
    uint32_t last_rec_dropped = UINT32_MAX;
    uint32_t last_lost = UINT32_MAX;
    uint32_t last_breaks = UINT32_MAX;
    uint32_t last_stream_second = UINT32_MAX;
    uint32_t last_resets = UINT32_MAX;
    uint32_t last_setups = UINT32_MAX;
    bool last_armed = false;
    bool armed = false;
    bool restart_after_rate_change = false;

    usb_recorder_init();
#endif

    backlight_on();
    draw_dashboard_static();

    while (!done && usb_get_mode() == USB_MODE_DAC)
    {
        struct usb_audio_debug_snapshot snapshot;
        uint16_t peak_l = 0;
        uint16_t peak_r = 0;
        usb_audio_get_debug_snapshot(&snapshot);
        bool streaming = snapshot.active && snapshot.playing &&
                         snapshot.alternate == 1;
        int action = get_action(CONTEXT_WPS, HZ / 20);

        switch (action)
        {
        case ACTION_WPS_VOLUP:
            adjust_volume(1);
            break;
        case ACTION_WPS_VOLDOWN:
            adjust_volume(-1);
            break;
#ifdef FIIO_X5_USB_HID_LINK
        case ACTION_WPS_PLAY:
            usb_hid_send(HID_USAGE_PAGE_CONSUMER,
                         HID_CONSUMER_USAGE_PLAY_PAUSE);
            break;
        case ACTION_WPS_SKIPNEXT:
            usb_hid_send(HID_USAGE_PAGE_CONSUMER,
                         HID_CONSUMER_USAGE_SCAN_NEXT_TRACK);
            break;
        case ACTION_WPS_SKIPPREV:
            usb_hid_send(HID_USAGE_PAGE_CONSUMER,
                         HID_CONSUMER_USAGE_SCAN_PREVIOUS_TRACK);
            break;
        case ACTION_WPS_STOP:
            usb_hid_send(HID_USAGE_PAGE_CONSUMER,
                         HID_CONSUMER_USAGE_STOP);
            break;
        case ACTION_WPS_SEEKFWD:
            usb_hid_send(HID_USAGE_PAGE_CONSUMER,
                         HID_CONSUMER_USAGE_FAST_FORWARD);
            break;
        case ACTION_WPS_SEEKBACK:
            usb_hid_send(HID_USAGE_PAGE_CONSUMER,
                         HID_CONSUMER_USAGE_REWIND);
            break;
#endif
#ifdef FIIO_X5_USB_RECORDING
        /* Center is now source Play/Pause. Long-press Shortcuts owns the
         * optional local USB recording control. */
        case ACTION_WPS_QUICKSCREEN:
        {
            struct usb_recorder_snapshot recording;
            usb_recorder_get_status(&recording);
            restart_after_rate_change = false;
            if (recording.state == USB_REC_STARTING ||
                recording.state == USB_REC_ACTIVE)
                usb_recorder_stop();
            else if (armed)
                armed = false;
            else if (streaming)
                usb_recorder_start(snapshot.frequency);
            else
                armed = true;
            break;
        }
#endif
        case ACTION_WPS_BROWSE:
        case ACTION_WPS_MENU:
        case ACTION_STD_CANCEL:
            done = true;
            continue;
        default:
            break;
        }

        usb_audio_take_peak_levels(&peak_l, &peak_r);
        int next_l = peak_segments(peak_l);
        int next_r = peak_segments(peak_r);

        usb_audio_get_debug_snapshot(&snapshot);
        streaming = snapshot.active && snapshot.playing &&
                    snapshot.alternate == 1;
        if (!streaming)
            next_l = next_r = 0;

        /* Instant attack with a short, deterministic release. */
        next_l = MAX(next_l, display_l - 4);
        next_r = MAX(next_r, display_r - 4);
        update_meter(82, display_l, next_l);
        update_meter(158, display_r, next_r);
        display_l = next_l;
        display_r = next_r;

        if (last_streaming != (int)streaming)
        {
            draw_stream_state(streaming);
            last_streaming = streaming;
        }
        if (last_frequency != snapshot.frequency || last_async != async)
        {
            draw_format(snapshot.frequency, async);
            last_async = async;
            last_frequency = snapshot.frequency;
        }

        bool muted = usb_audio_get_muted();
        if (last_volume != snapshot.volume || last_muted != (int)muted)
        {
            draw_volume(snapshot.volume, muted);
            last_volume = snapshot.volume;
            last_muted = muted;
        }

#ifdef FIIO_X5_USB_HID_LINK
        struct x5_link_metadata metadata;
        bool metadata_valid = usb_hid_x5_link_get_metadata(&metadata);
        if (last_metadata_valid != (int)metadata_valid ||
            (metadata_valid &&
             last_metadata_generation != metadata.generation))
        {
            draw_x5_link_metadata(&metadata, metadata_valid);
            last_metadata_valid = metadata_valid;
            last_metadata_generation = metadata.generation;
        }
#endif

        /* Queue depth and counters are diagnostic, not animation. Updating
         * them once per second leaves the GPIO LCD bus available to the VU. */
        if (++slow_status_divider >= 20)
        {
            draw_lcd_performance();
            draw_buffer(streaming ? snapshot.buffer_average : 0);
            /* Shown while the host really reads the rate feedback */
            async = streaming &&
                    snapshot.feedback_packets != last_feedback_packets;
            last_feedback_packets = snapshot.feedback_packets;
#ifndef FIIO_X5_USB_RECORDING
            draw_health(&snapshot);
#endif
            slow_status_divider = 0;
        }

#ifdef FIIO_X5_USB_RECORDING
        struct usb_recorder_snapshot recording;
        usb_recorder_get_status(&recording);

        if (armed && streaming &&
            recording.state != USB_REC_STARTING &&
            recording.state != USB_REC_ACTIVE &&
            recording.state != USB_REC_STOPPING)
        {
            if (usb_recorder_start(snapshot.frequency))
                armed = false;
            usb_recorder_get_status(&recording);
        }

        /* WAV has one fixed sample rate. Split transparently into a new file
         * if Windows changes format while recording. */
        if (recording.state == USB_REC_ACTIVE && streaming &&
            recording.frequency != snapshot.frequency)
        {
            restart_after_rate_change = true;
            usb_recorder_stop();
            usb_recorder_get_status(&recording);
        }
        else if (restart_after_rate_change && streaming &&
                 recording.state != USB_REC_STARTING &&
                 recording.state != USB_REC_ACTIVE &&
                 recording.state != USB_REC_STOPPING)
        {
            restart_after_rate_change =
                !usb_recorder_start(snapshot.frequency);
            usb_recorder_get_status(&recording);
        }

        uint32_t rec_second = recording.frequency == 0 ? 0 :
            recording.data_bytes / (recording.frequency * 4);
        /* Time by received data, so a paused or stopped stream holds it. */
        uint32_t lost = snapshot.frames_dropped;
        uint32_t breaks = snapshot.underflow_events;
        uint32_t stream_second = snapshot.packets_received /
                                 (usb_drv_port_speed() ? 8000 : 1000);
        uint32_t resets, setups;
        fiiox5_usb_link_state(&resets, &setups);
        if (last_rec_state != recording.state || last_armed != armed ||
            (stream_second == 0 &&
             (last_resets != resets || last_setups != setups)) ||
            last_lost != lost || last_breaks != breaks ||
            last_stream_second != stream_second ||
            last_rec_second != rec_second ||
            last_rec_dropped != recording.dropped_bytes)
        {
            draw_recording_status(armed, &recording, lost, breaks,
                                  stream_second, resets, setups);
            last_resets = resets;
            last_setups = setups;
            last_lost = lost;
            last_breaks = breaks;
            last_stream_second = stream_second;
            last_rec_state = recording.state;
            last_armed = armed;
            last_rec_second = rec_second;
            last_rec_dropped = recording.dropped_bytes;
        }
#endif
    }

#ifdef FIIO_X5_USB_RECORDING
    armed = false;
    usb_recorder_stop_and_wait();
#endif

    lcd_set_background(LCD_DEFAULT_BG);
    lcd_set_foreground(LCD_DEFAULT_FG);
    lcd_setfont(FONT_UI);
    return 0;
}
