/***************************************************************************
 * FiiO X5 raw local exit predicate for the exclusive Files screen.
 *
 * The Files USB profile does not expose HID, so these events must remain raw
 * even when the saved generic USB-HID setting is enabled.
 ****************************************************************************/
#ifndef FIIOX5_USB_EXIT_H
#define FIIOX5_USB_EXIT_H

static inline bool fiiox5_usb_exit_button(int button)
{
    return button == (BUTTON_BACK | BUTTON_REL) ||
           button == (BUTTON_SELECT | BUTTON_REL);
}

#endif /* FIIOX5_USB_EXIT_H */
