#ifndef FIIOX5_USB_UI_H
#define FIIOX5_USB_UI_H

const char *fiiox5_usb_mode_name(int mode);
int fiiox5_usb_dac_screen(void);

/* The menu of that screen, in settings_menu.c, and its item for recording */
int fiiox5_usb_dac_menu(void);
int fiiox5_usb_record_toggle(void);
bool fiiox5_usb_record_wanted(void);

#endif
