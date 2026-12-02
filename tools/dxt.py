"""Vita swizzled DXT5 codec (numpy)."""
import numpy as np


def morton_order(bw, bh):
    """Return list mapping linear storage index -> (bx,by) for vita swizzle (square)."""
    n = bw * bh
    idx = np.arange(n)
    x = np.zeros(n, np.int64); y = np.zeros(n, np.int64)
    m = min(bw, bh)
    bits = int(np.log2(m))
    for b in range(bits):
        y |= ((idx >> (2 * b)) & 1) << b
        x |= ((idx >> (2 * b + 1)) & 1) << b
    return x, y


def _c565(c):
    r = (c >> 11) & 31; g = (c >> 5) & 63; b = c & 31
    return np.stack([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], -1).astype(np.int32)


def decode_dxt5(data, w, h, swizzled=True):
    bw, bh = w // 4, h // 4
    blk = np.frombuffer(data, np.uint8, bw * bh * 16).reshape(-1, 16)
    a0 = blk[:, 0].astype(np.int32); a1 = blk[:, 1].astype(np.int32)
    abits = np.zeros(len(blk), np.uint64)
    for i in range(6):
        abits |= blk[:, 2 + i].astype(np.uint64) << np.uint64(8 * i)
    pal = np.zeros((len(blk), 8), np.int32)
    pal[:, 0] = a0; pal[:, 1] = a1
    big = a0 > a1
    for i in range(1, 7):
        pal[:, 1 + i] = np.where(big, ((7 - i) * a0 + i * a1) // 7, 0)
    for i in range(1, 5):
        pal[:, 1 + i] = np.where(big, pal[:, 1 + i], ((5 - i) * a0 + i * a1) // 5)
    pal[:, 6] = np.where(big, pal[:, 6], 0)
    pal[:, 7] = np.where(big, pal[:, 7], 255)
    ai = np.stack([((abits >> np.uint64(3 * k)) & np.uint64(7)).astype(np.int64) for k in range(16)], 1)
    alpha = np.take_along_axis(pal, ai, 1)
    c0 = blk[:, 8].astype(np.int32) | (blk[:, 9].astype(np.int32) << 8)
    c1 = blk[:, 10].astype(np.int32) | (blk[:, 11].astype(np.int32) << 8)
    cb = blk[:, 12:16].astype(np.uint32)
    cbits = cb[:, 0] | (cb[:, 1] << 8) | (cb[:, 2] << 16) | (cb[:, 3] << 24)
    C0 = _c565(c0); C1 = _c565(c1)
    cp = np.stack([C0, C1, (2 * C0 + C1) // 3, (C0 + 2 * C1) // 3], 1)
    ci = np.stack([((cbits >> (2 * k)) & 3).astype(np.int64) for k in range(16)], 1)
    col = np.take_along_axis(cp, ci[:, :, None].repeat(3, 2), 1)
    rgba = np.concatenate([col, alpha[:, :, None]], 2).astype(np.uint8).reshape(-1, 4, 4, 4)
    out = np.zeros((h, w, 4), np.uint8)
    if swizzled:
        x, y = morton_order(bw, bh)
    else:
        x = np.arange(bw * bh) % bw; y = np.arange(bw * bh) // bw
    out.reshape(bh, 4, bw, 4, 4).transpose(0, 2, 1, 3, 4)[y, x] = rgba
    return out


def encode_dxt5_alpha_white(alpha, color_blocks_src=None, swizzled=True):
    """Encode an (h,w) alpha image as DXT5 with white color. Exact for 2-level/8-level via min/max."""
    h, w = alpha.shape
    bw, bh = w // 4, h // 4
    a = alpha.reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3).reshape(bh, bw, 16).astype(np.int32)
    if swizzled:
        x, y = morton_order(bw, bh)
    else:
        x = np.arange(bw * bh) % bw; y = np.arange(bw * bh) // bw
    a = a[y, x]  # storage order
    mx = a.max(1); mn = a.min(1)
    a0 = mx.copy(); a1 = mn.copy()
    same = a0 == a1
    a0 = np.where(same & (a0 < 255), a0 + 1, a0)
    a1 = np.where(same & (a0 == 255) & (a1 == 255), 254, a1)
    pal = np.zeros((len(a), 8), np.int32)
    pal[:, 0] = a0; pal[:, 1] = a1
    for i in range(1, 7):
        pal[:, 1 + i] = ((7 - i) * a0 + i * a1) // 7
    d = np.abs(a[:, :, None] - pal[:, None, :])
    ai = d.argmin(2).astype(np.uint64)
    bits = np.zeros(len(a), np.uint64)
    for k in range(16):
        bits |= ai[:, k] << np.uint64(3 * k)
    out = np.zeros((len(a), 16), np.uint8)
    out[:, 0] = a0; out[:, 1] = a1
    for i in range(6):
        out[:, 2 + i] = ((bits >> np.uint64(8 * i)) & np.uint64(255)).astype(np.uint8)
    if color_blocks_src is not None:
        out[:, 8:16] = color_blocks_src
    else:
        out[:, 8:10] = 0xff; out[:, 10:12] = 0xff; out[:, 12:16] = 0
    return out.tobytes()
