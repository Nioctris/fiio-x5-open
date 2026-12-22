/***************************************************************************
 * Sliding from one screen to the next.
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of the GNU General Public License
 * as published by the Free Software Foundation; either version 2
 * of the License, or (at your option) any later version.
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY
 * KIND, either express or implied.
 ****************************************************************************/
#ifndef LCD_TRANSITION_H
#define LCD_TRANSITION_H

#include <stdbool.h>
#include "config.h"

enum lcd_transition
{
    LCD_TRANSITION_FORWARD, /* the new screen comes from the right */
    LCD_TRANSITION_BACK,    /* the new screen comes from the left */
};

/* Time for animations, in scans of the panel */
#define LCD_ANIM_HZ 62
unsigned int lcd_anim_clock(void);

#ifdef HAVE_LCD_SLIDE
/* Slide from what is shown to what the framebuffer holds and show that.
 * Returns false if it can't; then nothing has been shown. */
bool lcd_slide_run(bool forward);
#endif

#ifdef HAVE_LCD_TRANSITIONS
/* The calling thread is about to draw another screen. Updates are held back
 * until it waits for a button. Of several calls until then the first decides
 * the direction, unless a later one is sure of it. */
void lcd_transition_begin(enum lcd_transition direction, bool sure);
/* Show the new screen now, sliding or at once. */
void lcd_transition_end(bool slide);
/* For the panic screen: forget everything. */
void lcd_transition_drop(void);
/* For lcd_update_rect(): true if this update is not to be shown */
bool lcd_transition_holds_update(void);
/* For button_get(): the calling thread has nothing left to draw. */
void lcd_transition_idle(void);
#else
#define lcd_transition_begin(direction, sure) do { } while (0)
#define lcd_transition_end(slide) do { } while (0)
#define lcd_transition_drop() do { } while (0)
#define lcd_transition_idle() do { } while (0)
#endif

#endif /* LCD_TRANSITION_H */
