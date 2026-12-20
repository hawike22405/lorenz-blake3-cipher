/*!
 * Lorenz-BLAKE3 image cipher — research reference implementation.
 *
 * This is a reproducible reference skeleton that addresses the flaws
 * identified in the original audit:
 *   * random per-message IV (not plaintext-derived),
 *   * key separation (encryption key vs. authentication key),
 *   * non-linear S-box substitution (replaces linear RGB XOR mixing),
 *   * explicit Fisher–Yates permutation with invertible inverse,
 *   * BLAKE3 keyed-hash authentication tag without a construction-level forgery proof,
 *   * fixed-point Lorenz map (avoids Float64 RK4 portability problems).
 *
 * WARNING: This is a research prototype. It has NO security proof.
 * Do not use for sensitive real-world data. Use AES-GCM or
 * ChaCha20-Poly1305 instead.
 */

use blake3::Hasher;
use rand::{CryptoRng, RngCore};
use subtle::ConstantTimeEq;
pub const MAX_PAYLOAD: usize = 256 * 1024 * 1024;

pub fn payload_len(width: u32, height: u32, channels: u8) -> Option<usize> {
    if width == 0 || height == 0 || !(1..=4).contains(&channels) {
        return None;
    }
    let n = (width as usize)
        .checked_mul(height as usize)?
        .checked_mul(channels as usize)?;
    (n <= MAX_PAYLOAD).then_some(n)
}

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

/// Container magic bytes.
const MAGIC: &[u8; 8] = b"LRZIMG02";
/// Header size: 8 (magic) + 4 (width) + 4 (height) + 1 (channels) + 32 (nonce) + 32 (iv).
pub const HEADER_SIZE: usize = 81;
/// Authentication tag size in bytes (BLAKE3 output).
const TAG_SIZE: usize = 32;
// Fixed Lorenz parameters (public, constant). These are NOT secret.
const LORENZ_SIGMA: i64 = 10;
const LORENZ_RHO: i64 = 28;
const LORENZ_BETA_NUM: i64 = 8;
const LORENZ_BETA_DEN: i64 = 3;

// ---------------------------------------------------------------------------
// Fixed-point Lorenz attractor (Q32.32)
// ---------------------------------------------------------------------------
// Using 64-bit fixed-point arithmetic avoids Float64/RK4 portability issues.
// The map is iterated with a simple explicit Euler step; dt is fixed.

/// Iterate the Lorenz system for `steps` using fixed-point arithmetic.
/// Eight x-state bytes per retained step after 1000 discarded steps.
fn lorenz_stream(seed: u64, steps: usize) -> Vec<u8> {
    // Bounded initial conditions; Q32.32, simultaneous explicit Euler updates.
    let q = 1i128 << 32;
    let mut x = q + ((seed & 0xffff) as i128 * q / 65536);
    let mut y = q + (((seed >> 16) & 0xffff) as i128 * q / 65536);
    let mut z = q + ((seed >> 32) as i128);
    let mut out = Vec::with_capacity(steps * 8);
    for i in 0..steps + 1000 {
        let dx = LORENZ_SIGMA as i128 * (y - x);
        let dy = (x * (LORENZ_RHO as i128 * q - z) >> 32) - y;
        let dz = (x * y >> 32) - (LORENZ_BETA_NUM as i128 * z / LORENZ_BETA_DEN as i128);
        x += (42949673i128 * dx) >> 32;
        y += (42949673i128 * dy) >> 32;
        z += (42949673i128 * dz) >> 32;
        // This bound is a defensive invariant, not a chaotic-security argument.
        assert!([x, y, z].iter().all(|v| v.abs() < 1024 * q));
        if i >= 1000 {
            out.extend_from_slice(&(x as i64).to_le_bytes());
        }
    }
    out
}

fn payload_stream(keys: &Keys, iv: &[u8; 32], n: usize) -> Vec<u8> {
    let trajectory = lorenz_stream(keys.schedule_seed, 4096);
    let mut h = Hasher::new_keyed(&keys.enc_key);
    h.update(b"lrz02-payload");
    h.update(iv);
    h.update(&trajectory);
    let mut out = vec![0; n];
    h.finalize_xof().fill(&mut out);
    out
}

fn bounded(reader: &mut blake3::OutputReader, bound: usize) -> usize {
    let bound = bound as u64;
    let threshold = bound.wrapping_neg() % bound;
    loop {
        let mut b = [0; 8];
        reader.fill(&mut b);
        let x = u64::from_le_bytes(b);
        if x >= threshold {
            return (x % bound) as usize;
        }
    }
}

/// Derive a 64-bit Lorenz seed from BLAKE3 key material.
fn lorenz_seed(master_key: &[u8; 32], nonce: &[u8; 32]) -> u64 {
    let mut h = Hasher::new_keyed(master_key);
    h.update(b"lorenz-seed");
    h.update(nonce);
    let binding = h.finalize();
    let seed_bytes = binding.as_bytes();
    u64::from_le_bytes(seed_bytes[..8].try_into().unwrap())
}

// ---------------------------------------------------------------------------
// Keyed BLAKE3 helper (takes a slice, internally copies to [u8;32])
// ---------------------------------------------------------------------------

fn blake3_keyed(key: &[u8; 32], context: &[u8], input: &[u8]) -> [u8; 32] {
    let mut h = Hasher::new_keyed(key);
    h.update(context);
    h.update(input);
    let binding = h.finalize();
    let mut out = [0u8; 32];
    out.copy_from_slice(binding.as_bytes());
    out
}

// ---------------------------------------------------------------------------
// S-box (non-linear, invertible)
// ---------------------------------------------------------------------------
// A simple 8-bit S-box built from key material via BLAKE3-driven Fisher-Yates.

fn build_sbox(key: &[u8; 32]) -> [u8; 256] {
    let mut sbox = core::array::from_fn(|i| i as u8);
    let seed = blake3_keyed(key, b"lrz02-sbox", &[]);
    let mut reader = Hasher::new_keyed(&seed).finalize_xof();
    for i in (1..256).rev() {
        let j = bounded(&mut reader, i + 1);
        sbox.swap(i, j);
    }
    sbox
}

fn sbox_sub(data: &mut [u8], sbox: &[u8; 256]) {
    for b in data.iter_mut() {
        *b = sbox[*b as usize];
    }
}

// ---------------------------------------------------------------------------
// Key schedule
// ---------------------------------------------------------------------------

/// Derived keys produced from the master 32-byte key and 32-byte nonce.
pub struct Keys {
    pub enc_key: [u8; 32],  // for permutation + diffusion
    pub auth_key: [u8; 32], // for authentication tag
    pub sbox_key: [u8; 32], // for S-box derivation
    pub schedule_seed: u64, // for Lorenz stream
}

pub fn derive_keys(master_key: &[u8; 32], nonce: &[u8; 32]) -> Keys {
    let enc_key = blake3_keyed(master_key, b"lorenz-blake3-key-schedule", nonce);
    let auth_key = blake3_keyed(master_key, b"auth-key", &enc_key);
    let sbox_key = blake3_keyed(master_key, b"sbox-key", &auth_key);
    let schedule_seed = lorenz_seed(master_key, nonce);

    Keys {
        enc_key,
        auth_key,
        sbox_key,
        schedule_seed,
    }
}

// ---------------------------------------------------------------------------
// Permutation (Fisher–Yates)
// ---------------------------------------------------------------------------

/// Produce a final-position permutation array of length n using a keyed stream.
fn fisher_yates_perm(n: usize, enc_key: &[u8; 32]) -> Vec<u32> {
    let mut perm: Vec<u32> = (0..u32::try_from(n).unwrap()).collect();
    let seed = blake3_keyed(enc_key, b"lrz02-permutation", &[]);
    let mut reader = Hasher::new_keyed(&seed).finalize_xof();
    // Batch the reference reader's successive 8-byte reads, preserving rejection order.
    let mut bytes = [0u8; 8192];
    let mut offset = bytes.len();
    for i in (1..n).rev() {
        let bound = (i + 1) as u64;
        let threshold = bound.wrapping_neg() % bound;
        loop {
            if offset == bytes.len() {
                reader.fill(&mut bytes);
                offset = 0;
            }
            let x = u64::from_le_bytes(bytes[offset..offset + 8].try_into().unwrap());
            offset += 8;
            if x >= threshold {
                perm.swap(i, (x % bound) as usize);
                break;
            }
        }
    }
    perm
}
fn reorder(data: &mut [u8], perm: &[u32], inverse: bool) {
    assert_eq!(data.len(), perm.len());
    if let Ok(value) = std::env::var("LRZ_GPU_STREAMS") {
        #[cfg(feature = "cuda")]
        {
            extern "C" {
                fn gpu_perm(
                    host: *mut u8,
                    idx: *const u32,
                    n: usize,
                    inverse: i32,
                    count: i32,
                ) -> i32;
            }
            // Private caller supplies a complete bounded permutation. CUDA synchronizes before returning.
            let status = unsafe {
                gpu_perm(
                    data.as_mut_ptr(),
                    perm.as_ptr(),
                    data.len(),
                    inverse as i32,
                    value.parse().unwrap(),
                )
            };
            assert_eq!(status, 0, "CUDA permutation failed");
            return;
        }
        #[cfg(not(feature = "cuda"))]
        panic!("GPU streams {value} requested with CPU build");
    }
    let mut out = vec![0; data.len()];
    for (i, &j) in perm.iter().enumerate() {
        if inverse {
            out[j as usize] = data[i]
        } else {
            out[i] = data[j as usize]
        }
    }
    data.copy_from_slice(&out);
}
fn apply_perm(data: &mut [u8], p: &[u32]) {
    reorder(data, p, false)
}
fn apply_perm_inverse(data: &mut [u8], p: &[u32]) {
    reorder(data, p, true)
}
fn diffuse_forward(data: &mut [u8], sbox: &[u8; 256]) {
    let mut carry = 0;
    for b in data.iter_mut() {
        *b = sbox[(*b ^ carry) as usize];
        carry = *b;
    }
}
fn diffuse_backward(data: &mut [u8], sbox: &[u8; 256]) {
    let mut carry = 0;
    for b in data.iter_mut().rev() {
        *b = sbox[(*b ^ carry) as usize];
        carry = *b;
    }
}
fn undiffuse_backward(data: &mut [u8], sbox: &[u8; 256]) {
    let mut inv = [0; 256];
    for (i, &v) in sbox.iter().enumerate() {
        inv[v as usize] = i as u8;
    }
    let mut carry = 0;
    for b in data.iter_mut().rev() {
        let c = *b;
        *b = inv[c as usize] ^ carry;
        carry = c;
    }
}
fn undiffuse_forward(data: &mut [u8], sbox: &[u8; 256]) {
    let mut inv = [0; 256];
    for (i, &v) in sbox.iter().enumerate() {
        inv[v as usize] = i as u8;
    }
    let mut carry = 0;
    for b in data.iter_mut() {
        let c = *b;
        *b = inv[c as usize] ^ carry;
        carry = c;
    }
}

// ---------------------------------------------------------------------------
// Container format
// ---------------------------------------------------------------------------

pub struct Header {
    pub width: u32,
    pub height: u32,
    pub channels: u8,
    pub nonce: [u8; 32],
    pub iv: [u8; 32],
}

impl Header {
    pub fn serialize(&self) -> [u8; HEADER_SIZE] {
        let mut buf = [0u8; HEADER_SIZE];
        buf[0..8].copy_from_slice(MAGIC);
        buf[8..12].copy_from_slice(&self.width.to_le_bytes());
        buf[12..16].copy_from_slice(&self.height.to_le_bytes());
        buf[16] = self.channels;
        buf[17..49].copy_from_slice(&self.nonce);
        buf[49..81].copy_from_slice(&self.iv);
        buf
    }

    pub fn deserialize(buf: &[u8]) -> Option<Self> {
        if buf.len() < HEADER_SIZE || &buf[0..8] != MAGIC {
            return None;
        }
        let width = u32::from_le_bytes(buf[8..12].try_into().ok()?);
        let height = u32::from_le_bytes(buf[12..16].try_into().ok()?);
        let channels = buf[16];
        let mut nonce = [0u8; 32];
        nonce.copy_from_slice(&buf[17..49]);
        let mut iv = [0u8; 32];
        iv.copy_from_slice(&buf[49..81]);
        Some(Header {
            width,
            height,
            channels,
            nonce,
            iv,
        })
    }
}

/// Authentication tag: BLAKE3 keyed hash over header || ciphertext.
pub fn compute_tag(auth_key: &[u8; 32], header: &[u8], ciphertext: &[u8]) -> [u8; 32] {
    let mut h = Hasher::new_keyed(auth_key);
    h.update(header);
    h.update(ciphertext);
    let binding = h.finalize();
    let mut tag = [0u8; 32];
    tag.copy_from_slice(binding.as_bytes());
    tag
}

pub fn verify_tag(auth_key: &[u8; 32], header: &[u8], ciphertext: &[u8], tag: &[u8; 32]) -> bool {
    let expected = compute_tag(auth_key, header, ciphertext);
    bool::from(tag.ct_eq(&expected))
}

// ---------------------------------------------------------------------------
// Encrypt / Decrypt
// ---------------------------------------------------------------------------

pub struct CiphertextContainer {
    pub header: Header,
    pub payload: Vec<u8>,
    pub tag: [u8; 32],
}

impl CiphertextContainer {
    pub fn serialize(&self) -> Vec<u8> {
        let mut out = self.header.serialize().to_vec();
        out.extend_from_slice(&self.payload);
        out.extend_from_slice(&self.tag);
        out
    }

    pub fn deserialize(buf: &[u8]) -> Option<Self> {
        if buf.len() < HEADER_SIZE + TAG_SIZE {
            return None;
        }
        let header = Header::deserialize(&buf[0..HEADER_SIZE])?;
        let total_payload = payload_len(header.width, header.height, header.channels)?;
        if buf.len()
            != HEADER_SIZE
                .checked_add(total_payload)?
                .checked_add(TAG_SIZE)?
        {
            return None;
        }
        let payload = buf[HEADER_SIZE..HEADER_SIZE + total_payload].to_vec();
        let mut tag = [0u8; 32];
        tag.copy_from_slice(
            &buf[HEADER_SIZE + total_payload..HEADER_SIZE + total_payload + TAG_SIZE],
        );
        Some(CiphertextContainer {
            header,
            payload,
            tag,
        })
    }
}

/// Encrypt a raw interleaved byte buffer.
pub fn encrypt(
    master_key: &[u8; 32],
    plaintext: &[u8],
    width: u32,
    height: u32,
    channels: u8,
    rng: &mut (impl RngCore + CryptoRng + ?Sized),
) -> Result<CiphertextContainer, &'static str> {
    let expected = payload_len(width, height, channels).ok_or("invalid or oversized geometry")?;
    if expected != plaintext.len() {
        return Err("payload length does not match geometry");
    }
    // Random per-message nonce and IV.
    let mut nonce = [0u8; 32];
    let mut iv = [0u8; 32];
    rng.fill_bytes(&mut nonce);
    rng.fill_bytes(&mut iv);

    let keys = derive_keys(master_key, &nonce);
    let sbox = build_sbox(&keys.sbox_key);

    let lorenz_key_stream = payload_stream(&keys, &iv, plaintext.len());

    let mut data = plaintext.to_vec();

    // Step 1: XOR with Lorenz + IV stream (confusion).
    for (i, b) in data.iter_mut().enumerate() {
        *b ^= lorenz_key_stream[i];
    }

    // Step 2: Non-linear S-box substitution.
    sbox_sub(&mut data, &sbox);

    // Step 3: Fisher-Yates permutation (spatial scrambling).
    let perm = fisher_yates_perm(data.len(), &keys.enc_key);
    apply_perm(&mut data, &perm);

    // Step 4: Two-pass nonlinear feedback diffusion.
    diffuse_forward(&mut data, &sbox);
    diffuse_backward(&mut data, &sbox);

    // Step 5: XOR with IV again (binds ciphertext to IV).
    for (i, b) in data.iter_mut().enumerate() {
        *b ^= iv[i % 32];
    }

    let header = Header {
        width,
        height,
        channels,
        nonce,
        iv,
    };

    let tag = compute_tag(&keys.auth_key, &header.serialize(), &data);

    Ok(CiphertextContainer {
        header,
        payload: data,
        tag,
    })
}

/// Decrypt and verify. Returns None on authentication failure.
pub fn decrypt(master_key: &[u8; 32], container: &CiphertextContainer) -> Option<Vec<u8>> {
    if payload_len(
        container.header.width,
        container.header.height,
        container.header.channels,
    )? != container.payload.len()
    {
        return None;
    }
    let keys = derive_keys(master_key, &container.header.nonce);
    let sbox = build_sbox(&keys.sbox_key);

    // Verify authentication tag BEFORE any transformation (fail-fast).
    if !verify_tag(
        &keys.auth_key,
        &container.header.serialize(),
        &container.payload,
        &container.tag,
    ) {
        return None;
    }

    let mut data = container.payload.clone();
    let iv = &container.header.iv;

    // Inverse of Step 5.
    for (i, b) in data.iter_mut().enumerate() {
        *b ^= iv[i % 32];
    }

    // Inverse of Step 4 (reverse order of forward passes).
    undiffuse_backward(&mut data, &sbox);
    undiffuse_forward(&mut data, &sbox);

    // Inverse of Step 3.
    let perm = fisher_yates_perm(data.len(), &keys.enc_key);
    apply_perm_inverse(&mut data, &perm);

    // Inverse of Step 2 (inverse S-box).
    let inv_sbox = {
        let mut inv = [0u8; 256];
        for (i, &v) in sbox.iter().enumerate() {
            inv[v as usize] = i as u8;
        }
        inv
    };
    for b in data.iter_mut() {
        *b = inv_sbox[*b as usize];
    }

    // Inverse of Step 1.
    let n = data.len();
    let lorenz_bytes = payload_stream(&keys, iv, n);
    for (b, l) in data.iter_mut().zip(lorenz_bytes.iter().take(n)) {
        *b ^= *l;
    }

    Some(data)
}
