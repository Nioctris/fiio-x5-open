typedef unsigned char uint8_t;
typedef unsigned int uint32_t;

#define COMPRESSED ((const uint8_t *)0x80002000)
#define OUTPUT ((uint8_t *)0xa2000000)
#define OUTPUT_SIZE 12692u
#define STATUS (*(volatile uint32_t *)0xf4003ff0)

__attribute__((section(".text.start"), noreturn)) void start(void)
{
    const uint8_t *input = COMPRESSED;
    uint8_t *output = OUTPUT;
    uint8_t *output_end = OUTPUT + OUTPUT_SIZE;

    STATUS = 0x4c5a3401;
    while (output < output_end) {
        uint32_t token = *input++;
        uint32_t literal_length = token >> 4;
        uint32_t match_length;
        uint32_t offset;
        uint8_t value;
        uint8_t *match;

        if (literal_length == 15) {
            do {
                value = *input++;
                literal_length += value;
            } while (value == 255);
        }
        if (output + literal_length > output_end)
            goto fail;
        while (literal_length--)
            *output++ = *input++;
        if (output == output_end)
            break;

        offset = input[0] | ((uint32_t)input[1] << 8);
        input += 2;
        if (!offset || offset > (uint32_t)(output - OUTPUT))
            goto fail;

        match_length = token & 15;
        if (match_length == 15) {
            do {
                value = *input++;
                match_length += value;
            } while (value == 255);
        }
        match_length += 4;
        if (output + match_length > output_end)
            goto fail;
        match = output - offset;
        while (match_length--)
            *output++ = *match++;
    }

    STATUS = 0x4c5a3402;
    ((void (*)(void))OUTPUT)();

fail:
    STATUS = 0x4c5a34ff;
    for (;;)
        __asm__ volatile("wait");
}
