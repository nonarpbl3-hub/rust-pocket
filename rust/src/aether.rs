use std::convert::TryInto;

const MAGIC: &[u8; 4] = b"AETH";
const VERSION: u16 = 1;
const HEADER_LEN: usize = 20;
const MAX_INPUT: u64 = 48 * 1024 * 1024;
const CONTEXT_MODELS: usize = 8;
const MODEL_COUNT: usize = 9;
const TABLE_BITS: usize = 15;
const TABLE_SIZE: usize = 1 << TABLE_BITS;
const MATCH_BITS: usize = 16;
const MATCH_SIZE: usize = 1 << MATCH_BITS;

#[derive(Clone, Copy)]
struct Counter {
    zero: u16,
    one: u16,
}

impl Default for Counter {
    fn default() -> Self {
        Self { zero: 1, one: 1 }
    }
}

impl Counter {
    #[inline]
    fn probability_one(self) -> u16 {
        let numerator = (self.one as u32 + 1) * 4096;
        let denominator = self.zero as u32 + self.one as u32 + 2;
        (numerator / denominator).clamp(1, 4095) as u16
    }

    #[inline]
    fn update(&mut self, bit: u8) {
        if bit == 0 {
            self.zero = self.zero.saturating_add(1);
        } else {
            self.one = self.one.saturating_add(1);
        }

        if self.zero as u32 + self.one as u32 >= 220 {
            self.zero = ((self.zero as u32 + 1) >> 1).max(1) as u16;
            self.one = ((self.one as u32 + 1) >> 1).max(1) as u16;
        }
    }
}

#[derive(Clone, Copy)]
struct Prediction {
    contexts: [usize; CONTEXT_MODELS],
    probabilities: [u16; MODEL_COUNT],
    mixed: u16,
    final_probability: u16,
    row: usize,
}

struct AetherModel {
    history: Vec<u8>,
    tables: Vec<Vec<Counter>>,
    weights: [[u32; MODEL_COUNT]; 32],
    apm: [u16; 33],
    match_table: Vec<u32>,
    match_position: Option<usize>,
    match_run: u8,
    expected_byte: Option<u8>,
    word_hash: u32,
}

impl AetherModel {
    fn new(capacity: usize) -> Self {
        let tables = (0..CONTEXT_MODELS)
            .map(|_| vec![Counter::default(); TABLE_SIZE])
            .collect();

        let mut apm = [0u16; 33];
        for (index, value) in apm.iter_mut().enumerate() {
            *value = ((index as u32 * 4095) / 32) as u16;
        }

        Self {
            history: Vec::with_capacity(capacity.min(1 << 20)),
            tables,
            weights: [[4096; MODEL_COUNT]; 32],
            apm,
            match_table: vec![u32::MAX; MATCH_SIZE],
            match_position: None,
            match_run: 0,
            expected_byte: None,
            word_hash: 0x811C_9DC5,
        }
    }

    #[inline]
    fn back(&self, distance: usize) -> u8 {
        self.history
            .len()
            .checked_sub(distance)
            .map(|index| self.history[index])
            .unwrap_or(0)
    }

    #[inline]
    fn hash_values(seed: u32, values: &[u8]) -> usize {
        let mut hash = seed ^ 0x811C_9DC5;
        for value in values {
            hash ^= *value as u32;
            hash = hash.wrapping_mul(0x0100_0193);
            hash ^= hash >> 13;
        }
        (hash as usize) & (TABLE_SIZE - 1)
    }

    #[inline]
    fn contexts(&self, prefix: u8) -> [usize; CONTEXT_MODELS] {
        let b1 = self.back(1);
        let b2 = self.back(2);
        let b3 = self.back(3);
        let b4 = self.back(4);
        let b5 = self.back(5);
        let b6 = self.back(6);

        [
            Self::hash_values(0x01, &[prefix]),
            Self::hash_values(0x11, &[b1, prefix]),
            Self::hash_values(0x21, &[b2, b1, prefix]),
            Self::hash_values(0x31, &[b3, b2, b1, prefix]),
            Self::hash_values(0x41, &[b4, b3, b2, b1, prefix]),
            Self::hash_values(0x61, &[b6, b5, b4, b3, b2, b1, prefix]),
            Self::hash_values(0x51, &[b3, b1, prefix]),
            Self::hash_values(
                0x71,
                &[
                    (self.word_hash >> 24) as u8,
                    (self.word_hash >> 16) as u8,
                    (self.word_hash >> 8) as u8,
                    self.word_hash as u8,
                    prefix,
                ],
            ),
        ]
    }

    fn begin_byte(&mut self) {
        let position = self.history.len();
        self.expected_byte = None;

        if position >= 3 {
            let key = Self::hash_values(
                0xA37E,
                &[
                    self.history[position - 3],
                    self.history[position - 2],
                    self.history[position - 1],
                ],
            ) & (MATCH_SIZE - 1);

            let previous = self.match_table[key];
            self.match_table[key] = position.min(u32::MAX as usize) as u32;

            let continuing = self.match_position.filter(|&candidate| candidate < position);
            if let Some(candidate) = continuing {
                self.match_position = Some(candidate);
            } else if previous != u32::MAX && (previous as usize) < position {
                self.match_position = Some(previous as usize);
                self.match_run = 0;
            } else {
                self.match_position = None;
                self.match_run = 0;
            }

            if let Some(candidate) = self.match_position {
                self.expected_byte = self.history.get(candidate).copied();
            }
        } else {
            self.match_position = None;
            self.match_run = 0;
        }

        if self.expected_byte.is_none() {
            self.match_position = None;
            self.match_run = 0;
        }
    }

    #[inline]
    fn predict(&self, prefix: u8, bit_index: usize) -> Prediction {
        let contexts = self.contexts(prefix);
        let mut probabilities = [2048u16; MODEL_COUNT];

        for model in 0..CONTEXT_MODELS {
            probabilities[model] = self.tables[model][contexts[model]].probability_one();
        }

        if let Some(expected) = self.expected_byte {
            let expected_bit = (expected >> (7 - bit_index)) & 1;
            let confidence = (3 + self.match_run as i32).min(10);
            let delta = confidence * 170;
            probabilities[8] = if expected_bit == 1 {
                (2048 + delta).min(3900) as u16
            } else {
                (2048 - delta).max(196) as u16
            };
        }

        let row = (self.back(1) >> 3) as usize;
        let weights = &self.weights[row];
        let mut weighted_sum = 0u64;
        let mut weight_sum = 0u64;

        for index in 0..MODEL_COUNT {
            weighted_sum += probabilities[index] as u64 * weights[index] as u64;
            weight_sum += weights[index] as u64;
        }

        let mixed = (weighted_sum / weight_sum.max(1)).clamp(1, 4095) as u16;

        let scaled = mixed as usize * 32;
        let apm_index = (scaled >> 12).min(31);
        let fraction = (scaled & 4095) as i32;
        let left = self.apm[apm_index] as i32;
        let right = self.apm[apm_index + 1] as i32;
        let calibrated = (left + ((right - left) * fraction >> 12)).clamp(1, 4095) as u16;
        let final_probability =
            ((mixed as u32 * 3 + calibrated as u32) / 4).clamp(1, 4095) as u16;

        Prediction {
            contexts,
            probabilities,
            mixed,
            final_probability,
            row,
        }
    }

    #[inline]
    fn update(&mut self, prediction: Prediction, bit: u8) {
        let target = if bit == 1 { 4095i32 } else { 0i32 };
        let error = target - prediction.mixed as i32;

        for index in 0..MODEL_COUNT {
            let difference = prediction.probabilities[index] as i32 - prediction.mixed as i32;
            let delta = (error * difference) >> 22;
            let weight = &mut self.weights[prediction.row][index];
            *weight = (*weight as i32 + delta).clamp(512, 32768) as u32;
        }

        let apm_index = ((prediction.mixed as usize * 32 + 2048) >> 12).min(32);
        let apm_value = self.apm[apm_index] as i32;
        let mut adjustment = (target - apm_value) / 32;
        if adjustment == 0 && target != apm_value {
            adjustment = if target > apm_value { 1 } else { -1 };
        }
        self.apm[apm_index] =
            (apm_value + adjustment).clamp(1, 4095) as u16;

        for model in 0..CONTEXT_MODELS {
            self.tables[model][prediction.contexts[model]].update(bit);
        }
    }

    fn end_byte(&mut self, byte: u8) {
        if let Some(position) = self.match_position {
            if self.history.get(position).copied() == Some(byte) {
                self.match_position = Some(position + 1);
                self.match_run = self.match_run.saturating_add(1).min(7);
            } else {
                self.match_position = None;
                self.match_run = 0;
            }
        }

        if byte.is_ascii_alphanumeric() || byte == b'_' {
            self.word_hash = self
                .word_hash
                .rotate_left(5)
                .wrapping_mul(0x0100_0193)
                ^ byte as u32;
        } else {
            self.word_hash = 0x811C_9DC5;
        }

        self.history.push(byte);
    }
}

struct BitWriter {
    bytes: Vec<u8>,
    current: u8,
    used: u8,
}

impl BitWriter {
    fn new() -> Self {
        Self {
            bytes: Vec::new(),
            current: 0,
            used: 0,
        }
    }

    #[inline]
    fn write_bit(&mut self, bit: u8) {
        self.current = (self.current << 1) | (bit & 1);
        self.used += 1;
        if self.used == 8 {
            self.bytes.push(self.current);
            self.current = 0;
            self.used = 0;
        }
    }

    fn finish(mut self) -> Vec<u8> {
        if self.used != 0 {
            self.current <<= 8 - self.used;
            self.bytes.push(self.current);
        }
        self.bytes
    }
}

struct BitReader<'a> {
    data: &'a [u8],
    byte: usize,
    used: u8,
}

impl<'a> BitReader<'a> {
    fn new(data: &'a [u8]) -> Self {
        Self {
            data,
            byte: 0,
            used: 0,
        }
    }

    #[inline]
    fn read_bit(&mut self) -> u8 {
        if self.byte >= self.data.len() {
            return 0;
        }
        let value = (self.data[self.byte] >> (7 - self.used)) & 1;
        self.used += 1;
        if self.used == 8 {
            self.used = 0;
            self.byte += 1;
        }
        value
    }
}

const HALF: u64 = 1 << 31;
const QUARTER: u64 = 1 << 30;
const THREE_QUARTERS: u64 = 3 << 30;

struct ArithmeticEncoder {
    low: u64,
    high: u64,
    pending: u32,
    writer: BitWriter,
}

impl ArithmeticEncoder {
    fn new() -> Self {
        Self {
            low: 0,
            high: 0xFFFF_FFFF,
            pending: 0,
            writer: BitWriter::new(),
        }
    }

    #[inline]
    fn emit_with_pending(&mut self, bit: u8) {
        self.writer.write_bit(bit);
        for _ in 0..self.pending {
            self.writer.write_bit(bit ^ 1);
        }
        self.pending = 0;
    }

    fn encode(&mut self, bit: u8, probability_zero: u16) {
        let range = self.high - self.low + 1;
        let probability_zero = (probability_zero as u64).clamp(1, 4095);
        let zero_width = ((range * probability_zero) >> 12).max(1);
        let split = self.low + zero_width - 1;

        if bit == 0 {
            self.high = split;
        } else {
            self.low = split + 1;
        }

        loop {
            if self.high < HALF {
                self.emit_with_pending(0);
            } else if self.low >= HALF {
                self.emit_with_pending(1);
                self.low -= HALF;
                self.high -= HALF;
            } else if self.low >= QUARTER && self.high < THREE_QUARTERS {
                self.pending += 1;
                self.low -= QUARTER;
                self.high -= QUARTER;
            } else {
                break;
            }

            self.low <<= 1;
            self.high = (self.high << 1) | 1;
        }
    }

    fn finish(mut self) -> Vec<u8> {
        self.pending += 1;
        if self.low < QUARTER {
            self.emit_with_pending(0);
        } else {
            self.emit_with_pending(1);
        }
        self.writer.finish()
    }
}

struct ArithmeticDecoder<'a> {
    low: u64,
    high: u64,
    code: u64,
    reader: BitReader<'a>,
}

impl<'a> ArithmeticDecoder<'a> {
    fn new(data: &'a [u8]) -> Self {
        let mut reader = BitReader::new(data);
        let mut code = 0u64;
        for _ in 0..32 {
            code = (code << 1) | reader.read_bit() as u64;
        }
        Self {
            low: 0,
            high: 0xFFFF_FFFF,
            code,
            reader,
        }
    }

    fn decode(&mut self, probability_zero: u16) -> u8 {
        let range = self.high - self.low + 1;
        let probability_zero = (probability_zero as u64).clamp(1, 4095);
        let zero_width = ((range * probability_zero) >> 12).max(1);
        let split = self.low + zero_width - 1;

        let bit;
        if self.code <= split {
            bit = 0;
            self.high = split;
        } else {
            bit = 1;
            self.low = split + 1;
        }

        loop {
            if self.high < HALF {
                // No offset adjustment.
            } else if self.low >= HALF {
                self.code -= HALF;
                self.low -= HALF;
                self.high -= HALF;
            } else if self.low >= QUARTER && self.high < THREE_QUARTERS {
                self.code -= QUARTER;
                self.low -= QUARTER;
                self.high -= QUARTER;
            } else {
                break;
            }

            self.low <<= 1;
            self.high = (self.high << 1) | 1;
            self.code = (self.code << 1) | self.reader.read_bit() as u64;
        }

        bit
    }
}

fn crc32(data: &[u8]) -> u32 {
    let mut crc = !0u32;
    for byte in data {
        crc ^= *byte as u32;
        for _ in 0..8 {
            let mask = 0u32.wrapping_sub(crc & 1);
            crc = (crc >> 1) ^ (0xEDB8_8320 & mask);
        }
    }
    !crc
}

pub fn compress(input: &[u8]) -> Result<Vec<u8>, String> {
    if input.len() as u64 > MAX_INPUT {
        return Err("Input is larger than the 512 MiB safety limit".into());
    }

    let mut model = AetherModel::new(input.len());
    let mut encoder = ArithmeticEncoder::new();
    let mut prefix = 1u8;

    for byte in input {
        model.begin_byte();
        for bit_index in 0..8 {
            let bit = (byte >> (7 - bit_index)) & 1;
            let prediction = model.predict(prefix, bit_index);
            encoder.encode(bit, 4096 - prediction.final_probability);
            model.update(prediction, bit);
            prefix = (prefix << 1) | bit;
        }
        model.end_byte(*byte);
        prefix = 1;
    }

    let payload = encoder.finish();
    let mut archive = Vec::with_capacity(HEADER_LEN + payload.len());
    archive.extend_from_slice(MAGIC);
    archive.extend_from_slice(&VERSION.to_le_bytes());
    archive.extend_from_slice(&0u16.to_le_bytes());
    archive.extend_from_slice(&(input.len() as u64).to_le_bytes());
    archive.extend_from_slice(&crc32(input).to_le_bytes());
    archive.extend_from_slice(&payload);
    Ok(archive)
}

pub fn decompress(archive: &[u8]) -> Result<Vec<u8>, String> {
    if archive.len() < HEADER_LEN {
        return Err("File is too small to be an AETHER archive".into());
    }
    if &archive[0..4] != MAGIC {
        return Err("Invalid AETHER signature".into());
    }

    let version = u16::from_le_bytes(archive[4..6].try_into().unwrap());
    if version != VERSION {
        return Err(format!("Unsupported AETHER format version: {}", version));
    }

    let original_size = u64::from_le_bytes(archive[8..16].try_into().unwrap());
    if original_size > MAX_INPUT {
        return Err("Archive declares an output larger than the 512 MiB safety limit".into());
    }

    let expected_crc = u32::from_le_bytes(archive[16..20].try_into().unwrap());
    let size = original_size as usize;
    let mut output = Vec::with_capacity(size);
    let mut decoder = ArithmeticDecoder::new(&archive[HEADER_LEN..]);
    let mut model = AetherModel::new(size);
    let mut prefix = 1u8;

    for _ in 0..size {
        model.begin_byte();
        let mut byte = 0u8;
        for bit_index in 0..8 {
            let prediction = model.predict(prefix, bit_index);
            let bit = decoder.decode(4096 - prediction.final_probability);
            model.update(prediction, bit);
            byte = (byte << 1) | bit;
            prefix = (prefix << 1) | bit;
        }
        model.end_byte(byte);
        output.push(byte);
        prefix = 1;
    }

    if crc32(&output) != expected_crc {
        return Err("AETHER checksum mismatch: archive is damaged or incompatible".into());
    }
    Ok(output)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn roundtrip(input: &[u8]) {
        let archive = compress(input).expect("compression should succeed");
        let output = decompress(&archive).expect("decompression should succeed");
        assert_eq!(output, input);
        assert_eq!(&archive[..4], MAGIC);
    }

    #[test]
    fn roundtrip_empty() {
        roundtrip(&[]);
    }

    #[test]
    fn roundtrip_every_byte_value() {
        let input: Vec<u8> = (0..=255).collect();
        roundtrip(&input);
    }

    #[test]
    fn roundtrip_repetitive_data() {
        let input = b"ABRACADABRA and AETHER context mixing\n".repeat(2048);
        roundtrip(&input);
    }

    #[test]
    fn roundtrip_binary_noise() {
        let mut state = 0x1234_5678u32;
        let mut input = vec![0u8; 32_768];
        for byte in &mut input {
            state ^= state << 13;
            state ^= state >> 17;
            state ^= state << 5;
            *byte = state as u8;
        }
        roundtrip(&input);
    }

    #[test]
    fn detects_corruption() {
        let mut archive = compress(b"integrity check").unwrap();
        archive[16] ^= 0x80;
        assert!(decompress(&archive).is_err());
    }
}
