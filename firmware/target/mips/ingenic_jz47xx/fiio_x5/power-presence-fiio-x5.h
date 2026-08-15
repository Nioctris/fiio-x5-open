/***************************************************************************
 * Fail-closed AXP192 external-power classification and RAM-only telemetry
 * for the first-generation FiiO X5.
 *
 * Register 0x00 bits 7 and 5 are the documented physical ACIN and VBUS
 * presence indicators. Bit 0 is only the boot-source latch. Until the X5 is
 * measured unplugged, every other successful pattern without a presence bit
 * remains UNKNOWN rather than being allowed to authorize power-off.
 ****************************************************************************/

#ifndef POWER_PRESENCE_FIIO_X5_H
#define POWER_PRESENCE_FIIO_X5_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define FIIOX5_POWER_PRESENCE_MAGIC       0x58355031u /* "X5P1" */
#define FIIOX5_POWER_PRESENCE_VERSION     1u
#define FIIOX5_POWER_PRESENCE_RING_SIZE   8u
#define FIIOX5_POWER_PRESENCE_PRESENT_MASK 0xa0u

enum fiiox5_power_presence_class
{
    FIIOX5_POWER_PRESENCE_UNKNOWN = 0,
    FIIOX5_POWER_PRESENCE_ABSENT = 1,
    FIIOX5_POWER_PRESENCE_PRESENT = 2,
    FIIOX5_POWER_PRESENCE_CLASS_COUNT = 3,
};

struct fiiox5_power_presence_segment
{
    uint32_t start_tick;
    uint32_t end_tick;
    uint32_t samples;
    uint32_t meta;
};

struct fiiox5_power_presence_record
{
    uint32_t magic;
    uint32_t version;
    uint32_t total_calls;
    uint32_t ok_reads;
    uint32_t read_errors;
    uint32_t class_counts[FIIOX5_POWER_PRESENCE_CLASS_COUNT];
    uint32_t transition_count;
    uint32_t dropped_segments;
    uint32_t latest_tick;
    int32_t latest_result;
    uint32_t latest_input;
    uint32_t latest_meta;
    uint32_t last_present_tick;
    uint32_t last_unknown_tick;
    uint32_t last_absent_generation;
    struct fiiox5_power_presence_segment last_absent;
    uint32_t ring_count;
    uint32_t ring_head;
    struct fiiox5_power_presence_segment
        ring[FIIOX5_POWER_PRESENCE_RING_SIZE];
};

/* Segment/latest metadata layout. */
#define FIIOX5_POWER_META_CLASS_MASK  0x3u
#define FIIOX5_POWER_META_VALID       0x4u
#define FIIOX5_POWER_META_RAW_AND(m)  (((m) >> 8) & 0xffu)
#define FIIOX5_POWER_META_RAW_OR(m)   (((m) >> 16) & 0xffu)
#define FIIOX5_POWER_META_LAST_RAW(m) (((m) >> 24) & 0xffu)

static inline enum fiiox5_power_presence_class
fiiox5_power_presence_classify(int read_result, uint8_t raw)
{
    if (read_result != 0)
        return FIIOX5_POWER_PRESENCE_UNKNOWN;

    if ((raw & FIIOX5_POWER_PRESENCE_PRESENT_MASK) != 0)
        return FIIOX5_POWER_PRESENCE_PRESENT;

    if (raw == 0x00 || raw == 0x01)
        return FIIOX5_POWER_PRESENCE_ABSENT;

    return FIIOX5_POWER_PRESENCE_UNKNOWN;
}

/* This helper is deliberately unused by v145 policy code. It freezes the
 * fail-closed rule for later tests: one successful ABSENT sample is necessary
 * but will not by itself be sufficient for the future 20-minute policy. */
static inline bool fiiox5_power_presence_sample_allows_shutdown(
    int read_result, uint8_t raw)
{
    return fiiox5_power_presence_classify(read_result, raw) ==
           FIIOX5_POWER_PRESENCE_ABSENT;
}

static inline uint32_t fiiox5_power_presence_make_meta(
    enum fiiox5_power_presence_class power_class, bool valid, uint8_t raw_and,
    uint8_t raw_or, uint8_t last_raw)
{
    return (uint32_t)power_class |
           (valid ? FIIOX5_POWER_META_VALID : 0u) |
           ((uint32_t)raw_and << 8) |
           ((uint32_t)raw_or << 16) |
           ((uint32_t)last_raw << 24);
}

static inline void fiiox5_power_presence_init(
    struct fiiox5_power_presence_record *record)
{
    uint32_t *words = (uint32_t *)record;
    unsigned int i;

    for (i = 0; i < sizeof(*record) / sizeof(*words); ++i)
        words[i] = 0;

    record->magic = FIIOX5_POWER_PRESENCE_MAGIC;
    record->version = FIIOX5_POWER_PRESENCE_VERSION;
    record->latest_result = -1;
    record->latest_meta = fiiox5_power_presence_make_meta(
        FIIOX5_POWER_PRESENCE_UNKNOWN, false, 0xff, 0, 0);
}

static inline enum fiiox5_power_presence_class
fiiox5_power_presence_segment_class(
    const struct fiiox5_power_presence_segment *segment)
{
    return (enum fiiox5_power_presence_class)
        (segment->meta & FIIOX5_POWER_META_CLASS_MASK);
}

static inline bool fiiox5_power_presence_segment_valid(
    const struct fiiox5_power_presence_segment *segment)
{
    return (segment->meta & FIIOX5_POWER_META_VALID) != 0;
}

static inline void fiiox5_power_presence_note(
    struct fiiox5_power_presence_record *record, uint32_t tick,
    int read_result, uint8_t raw, uint32_t input)
{
    enum fiiox5_power_presence_class power_class =
        fiiox5_power_presence_classify(read_result, raw);
    bool valid = read_result == 0;
    struct fiiox5_power_presence_segment *segment = NULL;
    bool same_segment = false;

    if (record->magic != FIIOX5_POWER_PRESENCE_MAGIC ||
        record->version != FIIOX5_POWER_PRESENCE_VERSION)
        fiiox5_power_presence_init(record);

    record->total_calls++;
    if (valid)
        record->ok_reads++;
    else
        record->read_errors++;
    record->class_counts[power_class]++;

    record->latest_tick = tick;
    record->latest_result = read_result;
    record->latest_input = input;
    record->latest_meta = fiiox5_power_presence_make_meta(
        power_class, valid, valid ? raw : 0xff, valid ? raw : 0,
        valid ? raw : 0);

    if (power_class == FIIOX5_POWER_PRESENCE_PRESENT)
        record->last_present_tick = tick;
    else if (power_class == FIIOX5_POWER_PRESENCE_UNKNOWN)
        record->last_unknown_tick = tick;

    if (record->ring_count > 0)
    {
        unsigned int active =
            (record->ring_head + FIIOX5_POWER_PRESENCE_RING_SIZE - 1u) %
            FIIOX5_POWER_PRESENCE_RING_SIZE;
        segment = &record->ring[active];
        same_segment = fiiox5_power_presence_segment_class(segment) ==
                       power_class &&
                       fiiox5_power_presence_segment_valid(segment) == valid;
    }

    if (!same_segment)
    {
        if (segment != NULL &&
            fiiox5_power_presence_segment_class(segment) ==
                FIIOX5_POWER_PRESENCE_ABSENT)
        {
            record->last_absent = *segment;
            record->last_absent_generation++;
        }

        if (record->ring_count > 0)
            record->transition_count++;

        segment = &record->ring[record->ring_head];
        record->ring_head =
            (record->ring_head + 1u) % FIIOX5_POWER_PRESENCE_RING_SIZE;
        if (record->ring_count < FIIOX5_POWER_PRESENCE_RING_SIZE)
            record->ring_count++;
        else
            record->dropped_segments++;

        segment->start_tick = tick;
        segment->end_tick = tick;
        segment->samples = 1;
        segment->meta = fiiox5_power_presence_make_meta(
            power_class, valid, valid ? raw : 0xff, valid ? raw : 0,
            valid ? raw : 0);
        return;
    }

    segment->end_tick = tick;
    segment->samples++;
    if (valid)
    {
        uint8_t raw_and = FIIOX5_POWER_META_RAW_AND(segment->meta) & raw;
        uint8_t raw_or = FIIOX5_POWER_META_RAW_OR(segment->meta) | raw;
        segment->meta = fiiox5_power_presence_make_meta(
            power_class, true, raw_and, raw_or, raw);
    }
}

#endif /* POWER_PRESENCE_FIIO_X5_H */
