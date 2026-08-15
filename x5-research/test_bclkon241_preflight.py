#!/usr/bin/env python3
"""Executable host/source checks for the v140 BCLKON241 read-only preflight."""

import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def load_control(source):
    path = source / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def branch(text, start, end):
    first = text.index(start)
    return text[first:text.index(end, first)]


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    control = load_control(source)
    accepted = (
        "BCLKON241 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 "
        "i2sdiv=00000003/00000003 aiccr=010c4000/010c4000 "
        "aicsr=02000008/02000008 i2ssr=00000000/00000000 "
        "txfifo=0/0 dma=00000000/00000000:00000000/00000000 "
        "ipr=00000000/00000000 pins=000002cd/000002cd exact=1"
    )
    raw, fifo, dma, pins, accepting = control.bclkon241_parse_preflight(accepted)
    require(accepting and fifo == (0, 0) and dma == (0, 0, 0, 0, 0, 0) and
            pins == (control.BCLKON241_I2S_PIN_STATE,) * 2 and
            raw[0] == raw[1] == control.BCLKON241_BASELINE_CPPCR1,
            "exact BCLKON241 baseline/DMA/FIFO/pinmux preflight was not accepted")
    *_, accepting = control.bclkon241_parse_preflight(accepted + "\r\n")
    require(accepting, "BCLKON241 preflight did not accept its CRLF transport terminator")
    monitor = object.__new__(control.X5Monitor)
    monitor.rx_buffer = bytearray(b"BCLKON241 boundary \t\r\n")
    require(monitor.read_line() == "BCLKON241 boundary \t",
            "monitor read_line normalized non-transport BCLKON241 whitespace")
    for response in (
        accepted.replace("pins=000002cd/000002cd", "pins=000002c9/000002cd"),
        accepted.replace("dma=00000000/00000000:00000000/00000000",
                         "dma=00000001/00000000:00000000/00000000"),
        accepted.replace("txfifo=0/0", "txfifo=1/0"),
        accepted.replace("ipr=00000000/00000000", "ipr=00000001/00000000"),
        accepted.replace("aicsr=02000008/02000008", "aicsr=02000008/02000000"),
        accepted.replace("exact=1", "exact=0"),
        accepted + " ",
        accepted + "\t",
        accepted + " trailing",
    ):
        try:
            *_, good = control.bclkon241_parse_preflight(response)
        except RuntimeError:
            continue
        require(not good, f"invalid BCLKON241 preflight accepted: {response}")

    debug = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
             "debug-fiio_x5.c").read_text()
    sample = branch(debug,
                    'else if (!strcmp(command, "bclkon241-preflight"))',
                    'else if (!strcmp(command, "bclkon241-arm"))')
    require(all(sample.count(item) == 2 for item in (
                "REG_CPM_CPPCR1;", "REG_CPM_I2SCDR;", "REG_AIC_I2SCR;",
                "REG_AIC_I2SDIV;", "REG_AIC_CR;", "REG_AIC_SR;",
                "REG_AIC_I2SSR;", "__aic_get_transmit_resident();",
                "REG_DMAC_DCCSR(DMA_AIC_TX_CHANNEL);",
                "REG_DMAC_DTCR(DMA_AIC_TX_CHANNEL);",
                "REG_DMAC_DMAIPR(0) & BIT0;", "bclkon241_i2s_pin_state();")) and "udelay(100);" in sample,
            "preflight must make two separated raw baseline/DMA/FIFO/pinmux samples")
    require(not any(item in sample for item in (
                "REG_CPM_CPPCR1 =", "REG_CPM_I2SCDR =", "REG_AIC_I2SCR =",
                "REG_AIC_I2SDIV =", "REG_AIC_CR =", "AIC_DR")),
            "BCLKON241 preflight contains an MMIO/FIFO write")
    print("BCLKON241_PREFLIGHT_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
