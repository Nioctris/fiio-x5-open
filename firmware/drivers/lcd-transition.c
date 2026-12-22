/***************************************************************************
 * Sliding from one screen to the next, see lcd-transition.h.
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of the GNU General Public License
 * as published by the Free Software Foundation; either version 2
 * of the License, or (at your option) any later version.
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY
 * KIND, either express or implied.
 ****************************************************************************/

#include "config.h"
#include <string.h>
#include "button.h"
#include "kernel.h"
#include "lcd.h"
#include "lcd-transition.h"
#include "thread.h"

#ifndef HAVE_LCD_SLIDE
#define SLIDE_TICKS (HZ/5)
#endif
/* A screen that keeps drawing without asking for a button shows up then. */
#define HOLD_TICKS  (HZ/3)

extern struct frame_buffer_t lcd_framebuffer_default;

#ifndef HAVE_LCD_SLIDE
static fb_data old_screen[LCD_WIDTH * LCD_HEIGHT];
static fb_data new_screen[LCD_WIDTH * LCD_HEIGHT];
#endif

static volatile bool holding;
static bool drawn;   /* an update has been held back */
static bool certain; /* the direction does not change any more */
static enum lcd_transition way;
static unsigned int owner; /* the thread that changes the screen */
static long hold_end;

void lcd_transition_begin(enum lcd_transition direction, bool sure)
{
    if (holding)
    {
        if (sure && !certain)
        {
            way = direction;
            certain = true;
        }
        return;
    }

#ifndef HAVE_LCD_SLIDE
    memcpy(old_screen, lcd_framebuffer_default.fb_ptr, sizeof(old_screen));
#endif
    way = direction;
    certain = sure;
    drawn = false;
    owner = thread_self();
    hold_end = current_tick + HOLD_TICKS;
    holding = true;
}

#ifndef HAVE_LCD_SLIDE
unsigned int lcd_anim_clock(void)
{
    return (unsigned long)current_tick * LCD_ANIM_HZ / HZ;
}

/* The left "split" columns show the right part of one screen, the others the
 * left part of the other one. */
static void draw_split(const fb_data *left, const fb_data *right, int split)
{
    fb_data *row = lcd_framebuffer_default.fb_ptr;

    for (int y = 0; y < LCD_HEIGHT; y++)
    {
        memcpy(row, left + LCD_WIDTH - split, split * sizeof(*row));
        memcpy(row + split, right, (LCD_WIDTH - split) * sizeof(*row));
        row += LCD_WIDTH;
        left += LCD_WIDTH;
        right += LCD_WIDTH;
    }
}

static void slide_screens(void)
{
    const size_t size = sizeof(new_screen);
    long start = current_tick;

    memcpy(new_screen, lcd_framebuffer_default.fb_ptr, size);
    if (!memcmp(old_screen, new_screen, size))
        return;

    /* The release of the button that led here may be waiting already. */
    while (button_queue_count() <= 1)
    {
        /* One frame ahead: it is seen when it has been sent. */
        int left = SLIDE_TICKS - (current_tick - start) - 2;
        if (left <= 0)
            break;

        /* Fast at first, then slower: the way left shrinks with its square */
        int rest = LCD_WIDTH * left * left / (SLIDE_TICKS * SLIDE_TICKS);

        if (way == LCD_TRANSITION_FORWARD)
            draw_split(old_screen, new_screen, rest);
        else
            draw_split(new_screen, old_screen, LCD_WIDTH - rest);
        lcd_update();
        sleep(HZ/50);
    }
    memcpy(lcd_framebuffer_default.fb_ptr, new_screen, size);
}
#endif /* !HAVE_LCD_SLIDE */

void lcd_transition_end(bool slide)
{
    if (!holding)
        return;

    holding = false;
    if (!drawn)
        return;

    struct viewport *last_vp = lcd_set_viewport(NULL);
#ifdef HAVE_LCD_SLIDE
    if (!slide || !lcd_slide_run(way == LCD_TRANSITION_FORWARD))
        lcd_update();
#else
    if (slide)
        slide_screens();
    lcd_update();
#endif
    lcd_set_viewport(last_vp);
}

void lcd_transition_drop(void)
{
    holding = false;
}

bool lcd_transition_holds_update(void)
{
    if (!holding)
        return false;

    drawn = true;
    if (thread_self() == owner && TIME_AFTER(current_tick, hold_end))
        lcd_transition_end(true); /* shows this update, too */
    return true;
}

void lcd_transition_idle(void)
{
    if (holding && drawn && thread_self() == owner)
        lcd_transition_end(true);
}
