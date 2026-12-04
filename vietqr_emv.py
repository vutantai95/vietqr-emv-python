"""vietqr_emv — Zero-dependency Pure Python EMVCo / Napas 247 VietQR SDK & Offline SVG QR Generator.

Features:
- 52 Vietnamese bank BINs (official SBV / Napas 247 codes)
- Dynamic & static EMVCo payload generation + TLV parser & decoder
- Standard CRC-16/CCITT-FALSE (poly=0x1021, init=0xFFFF) verification
- Built-in pure-Python ISO/IEC 18004 QR Code SVG renderer (Versions 1-10, Byte Mode, ECC-L)
  requiring ZERO third-party libraries (no Pillow, no qrcode, no network calls).
"""
from __future__ import annotations

import argparse
import sys
import unicodedata
from pathlib import Path

__version__ = "1.2.0"

NAPAS_AID = "A000000727"

# Official SBV / Napas 247 6-digit Bank Identification Numbers (52 Vietnamese banks & digital banks)
BANK_BINS: dict[str, tuple[str, str]] = {
    "TCB": ("970407", "Techcombank"),
    "VCB": ("970436", "Vietcombank"),
    "MB": ("970422", "MB Bank"),
    "BIDV": ("970418", "BIDV"),
    "ICB": ("970415", "VietinBank"),
    "VBA": ("970405", "Agribank"),
    "ACB": ("970416", "ACB"),
    "VPB": ("970432", "VPBank"),
    "TPB": ("970423", "TPBank"),
    "STB": ("970403", "Sacombank"),
    "HDB": ("970437", "HDBank"),
    "VIB": ("970441", "VIB"),
    "SHB": ("970443", "SHB"),
    "EIB": ("970431", "Eximbank"),
    "MSB": ("970426", "MSB"),
    "OCB": ("970448", "OCB"),
    "LPB": ("970449", "LPBank"),
    "SEAB": ("970440", "SeABank"),
    "NAB": ("970428", "Nam A Bank"),
    "ABB": ("970425", "ABBank"),
    "BAB": ("970409", "Bac A Bank"),
    "SCB": ("970429", "SCB"),
    "PBVN": ("970439", "Public Bank Vietnam"),
    "CAKE": ("546034", "CAKE by VPBank"),
    "UBANK": ("546035", "Ubank by VPBank"),
    "TIMO": ("963388", "Timo by BVBank"),
    "BVB": ("970454", "BVBank (VietCapital)"),
    "VCCB": ("970454", "VietCapital Bank"),
    "VAB": ("970427", "VietABank"),
    "NCB": ("970419", "NCB"),
    "KLB": ("970452", "KienlongBank"),
    "PGB": ("970430", "PGBank"),
    "VIETBANK": ("970433", "VietBank"),
    "BAOVIET": ("970438", "BaoViet Bank"),
    "SGB": ("970400", "SaigonBank"),
    "COOPBANK": ("970446", "Co-opBank"),
    "GPB": ("970408", "GPBank"),
    "CBB": ("970444", "CBBank"),
    "OCEANBANK": ("970414", "OceanBank"),
    "MBV": ("970414", "MBV (Modern Bank)"),
    "DONGA": ("970406", "DongA Bank"),
    "VIKKI": ("970406", "Vikki Digital Bank"),
    "SHBVN": ("970424", "Shinhan Bank Vietnam"),
    "WOO": ("970457", "Woori Bank Vietnam"),
    "HSBC": ("458761", "HSBC Vietnam"),
    "SCVN": ("970410", "Standard Chartered VN"),
    "UOB": ("970458", "UOB Vietnam"),
    "CIMB": ("422589", "CIMB Vietnam"),
    "HLBVN": ("970442", "Hong Leong Bank VN"),
    "IVB": ("970434", "Indovina Bank"),
    "VRB": ("970421", "VRB"),
    "KEBHANA": ("970467", "KEB Hana Bank"),
    "IBK": ("970455", "IBK Vietnam"),
    "KBank": ("668888", "KBank Vietnam"),
    "DBS": ("796500", "DBS Bank"),
    "VNPT": ("971011", "VNPT Money"),
    "VIETTEL": ("971005", "Viettel Money"),
}

BIN_TO_BANK: dict[str, tuple[str, str]] = {}
for _code, (_bin, _name) in BANK_BINS.items():
    BIN_TO_BANK.setdefault(_bin, (_code, _name))


def _tlv(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def sanitize_ascii(text: str, max_len: int = 50) -> str:
    """Convert Vietnamese diacritics to clean ASCII safe for banking memos."""
    text = text.replace("đ", "d").replace("Đ", "D")
    norm = unicodedata.normalize("NFKD", text)
    clean = "".join(ch for ch in norm if not unicodedata.combining(ch))
    clean = "".join(ch for ch in clean if 32 <= ord(ch) <= 126)
    return " ".join(clean.split())[:max_len]


def crc16_ccitt(data: bytes) -> str:
    """Compute CRC-16/CCITT-FALSE (poly=0x1021, init=0xFFFF) as 4 uppercase hex digits."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def resolve_bank_bin(bank: str) -> str:
    code = bank.strip().upper()
    if code.isdigit() and len(code) == 6:
        return code
    if code in BANK_BINS:
        return BANK_BINS[code][0]
    for k, (b, _) in BANK_BINS.items():
        if k.upper() == code:
            return b
    raise ValueError(
        f"Unknown bank code or BIN: {bank!r}. Pass a 6-digit BIN or a supported short code."
    )


def generate_vietqr_payload(
    bank: str,
    account_no: str,
    amount: int | float | None = None,
    memo: str = "",
    to_card: bool = False,
) -> str:
    """Build a standard EMVCo / Napas 247 VietQR string offline."""
    bank_bin = resolve_bank_bin(bank)
    acc = "".join(account_no.split())
    if not acc:
        raise ValueError("account_no cannot be empty")

    beneficiary = _tlv("00", bank_bin) + _tlv("01", acc)
    service_code = "QRIBFTTC" if to_card else "QRIBFTTA"
    merchant_info = _tlv("00", NAPAS_AID) + _tlv("01", beneficiary) + _tlv("02", service_code)

    is_dynamic = amount is not None and float(amount) > 0
    parts = [
        _tlv("00", "01"),
        _tlv("01", "12" if is_dynamic else "11"),
        _tlv("38", merchant_info),
        _tlv("53", "704"),
    ]
    if is_dynamic:
        parts.append(_tlv("54", str(int(round(float(amount))))))
    parts.append(_tlv("58", "VN"))

    clean_memo = sanitize_ascii(memo, max_len=50)
    if clean_memo:
        parts.append(_tlv("62", _tlv("08", clean_memo)))

    body_without_crc = "".join(parts) + "6304"
    checksum = crc16_ccitt(body_without_crc.encode("ascii"))
    return body_without_crc + checksum


def parse_tlv(payload: str) -> dict[str, str]:
    """Parse top-level EMVCo TLV fields into a dictionary."""
    idx = 0
    out: dict[str, str] = {}
    n = len(payload)
    while idx + 4 <= n:
        tag = payload[idx : idx + 2]
        length = int(payload[idx + 2 : idx + 4])
        val_start = idx + 4
        val_end = val_start + length
        out[tag] = payload[val_start:val_end]
        idx = val_end
    return out


def verify_vietqr_crc(payload: str) -> bool:
    """Verify the trailing CRC16-CCITT checksum of a VietQR payload."""
    if len(payload) < 8 or payload[-8:-4] != "6304":
        return False
    expected = crc16_ccitt(payload[:-4].encode("ascii"))
    return payload[-4:].upper() == expected


def decode_vietqr(payload: str) -> dict:
    """Decode an EMVCo VietQR payload into structured fields."""
    top = parse_tlv(payload)
    m38 = parse_tlv(top.get("38", "")) if "38" in top else {}
    beneficiary = parse_tlv(m38.get("01", "")) if "01" in m38 else {}
    bank_bin = beneficiary.get("00", "")
    bank_code, bank_name = BIN_TO_BANK.get(bank_bin, ("UNKNOWN", "Unknown Bank"))
    extra = parse_tlv(top.get("62", "")) if "62" in top else {}
    return {
        "crc_valid": verify_vietqr_crc(payload),
        "dynamic": top.get("01") == "12",
        "aid": m38.get("00", ""),
        "service_code": m38.get("02", ""),
        "bank_bin": bank_bin,
        "bank_code": bank_code,
        "bank_name": bank_name,
        "account_no": beneficiary.get("01", ""),
        "currency": top.get("53", ""),
        "amount": int(top["54"]) if top.get("54", "").isdigit() else None,
        "country": top.get("58", ""),
        "memo": extra.get("08", ""),
    }


# ---------------------------------------------------------------------------
# Pure-Python Offline ISO/IEC 18004 QR Code SVG Renderer (Versions 1-10, ECC-L)
# ---------------------------------------------------------------------------

_VERSION_SPECS = [
    None,
    (26, 7, 1, 19, 0, 0),
    (44, 10, 1, 34, 0, 0),
    (70, 15, 1, 55, 0, 0),
    (100, 20, 1, 80, 0, 0),
    (134, 26, 1, 108, 0, 0),
    (172, 18, 2, 68, 0, 0),
    (196, 20, 2, 78, 0, 0),
    (242, 24, 2, 97, 0, 0),
    (292, 30, 2, 116, 0, 0),
    (346, 18, 2, 68, 2, 69),
]

_ALIGN_CENTERS = [
    None,
    [],
    [6, 18],
    [6, 22],
    [6, 26],
    [6, 30],
    [6, 34],
    [6, 22, 38],
    [6, 24, 42],
    [6, 26, 46],
    [6, 28, 50],
]

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    return 0 if (a == 0 or b == 0) else _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_remainder(data: list[int], ec_len: int) -> list[int]:
    poly = [1]
    for i in range(ec_len):
        nxt = [0] * (len(poly) + 1)
        fac = _GF_EXP[i]
        for j, coeff in enumerate(poly):
            nxt[j] ^= coeff
            nxt[j + 1] ^= _gf_mul(coeff, fac)
        poly = nxt
    rem = [0] * ec_len
    for byte in data:
        fac = byte ^ rem[0]
        rem = rem[1:] + [0]
        if fac:
            for j in range(ec_len):
                rem[j] ^= _gf_mul(poly[j + 1], fac)
    return rem


def _bch_format(ec_bits: int, mask: int) -> int:
    data = (ec_bits << 3) | mask
    rem = data << 10
    for i in range(14, 9, -1):
        if (rem >> i) & 1:
            rem ^= 0x537 << (i - 10)
    return ((data << 10) | rem) ^ 0x5412


def _bch_version(version: int) -> int:
    rem = version << 12
    for i in range(17, 11, -1):
        if (rem >> i) & 1:
            rem ^= 0x1F25 << (i - 12)
    return (version << 12) | rem


def qr_matrix(text: str) -> list[list[int]]:
    """Encode UTF-8 text into a boolean QR module matrix (0=light, 1=dark)."""
    raw = text.encode("utf-8")
    version = 0
    for v in range(1, len(_VERSION_SPECS)):
        spec = _VERSION_SPECS[v]
        assert spec is not None
        total_data = spec[2] * spec[3] + spec[4] * spec[5]
        count_bits = 8 if v <= 9 else 16
        if 4 + count_bits + len(raw) * 8 <= total_data * 8:
            version = v
            break
    if version == 0:
        raise ValueError("QR payload too long (max 271 bytes)")

    spec = _VERSION_SPECS[version]
    assert spec is not None
    _, ec_per_blk, g1_cnt, g1_data, g2_cnt, g2_data = spec
    total_data_cw = g1_cnt * g1_data + g2_cnt * g2_data

    bits: list[int] = []

    def push_bits(val: int, length: int) -> None:
        for shift in range(length - 1, -1, -1):
            bits.append((val >> shift) & 1)

    push_bits(0b0100, 4)
    push_bits(len(raw), 8 if version <= 9 else 16)
    for b in raw:
        push_bits(b, 8)
    for _ in range(min(4, total_data_cw * 8 - len(bits))):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_cw = []
    for i in range(0, len(bits), 8):
        val = 0
        for j in range(8):
            val = (val << 1) | bits[i + j]
        data_cw.append(val)
    pads = (0xEC, 0x11)
    p = 0
    while len(data_cw) < total_data_cw:
        data_cw.append(pads[p & 1])
        p += 1

    data_blocks, ec_blocks = [], []
    off = 0
    for _ in range(g1_cnt):
        blk = data_cw[off : off + g1_data]
        off += g1_data
        data_blocks.append(blk)
        ec_blocks.append(_rs_remainder(blk, ec_per_blk))
    for _ in range(g2_cnt):
        blk = data_cw[off : off + g2_data]
        off += g2_data
        data_blocks.append(blk)
        ec_blocks.append(_rs_remainder(blk, ec_per_blk))

    codewords: list[int] = []
    for i in range(max(g1_data, g2_data)):
        for blk in data_blocks:
            if i < len(blk):
                codewords.append(blk[i])
    for i in range(ec_per_blk):
        for ec in ec_blocks:
            codewords.append(ec[i])

    size = version * 4 + 17
    mod = [[0] * size for _ in range(size)]
    func = [[0] * size for _ in range(size)]

    def set_func(r: int, c: int, dark: bool) -> None:
        if 0 <= r < size and 0 <= c < size:
            mod[r][c] = 1 if dark else 0
            func[r][c] = 1

    def draw_finder(top: int, left: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                dist = max(abs(dr - 3), abs(dc - 3))
                set_func(top + dr, left + dc, dist not in (2, 4))

    draw_finder(0, 0)
    draw_finder(0, size - 7)
    draw_finder(size - 7, 0)

    for i in range(8, size - 8):
        set_func(6, i, i % 2 == 0)
        set_func(i, 6, i % 2 == 0)

    centers = _ALIGN_CENTERS[version] or []
    last = len(centers) - 1
    for ri, r in enumerate(centers):
        for ci, c in enumerate(centers):
            if (ri == 0 and ci == 0) or (ri == 0 and ci == last) or (ri == last and ci == 0):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    set_func(r + dr, c + dc, max(abs(dr), abs(dc)) != 1)

    for i in range(9):
        if i != 6:
            set_func(8, i, False)
            set_func(i, 8, False)
    for i in range(size - 8, size):
        set_func(8, i, False)
        set_func(i, 8, False)
    set_func(size - 8, 8, True)

    if version >= 7:
        vb = _bch_version(version)
        for i in range(18):
            bit = bool((vb >> i) & 1)
            a = size - 11 + (i % 3)
            b = i // 3
            set_func(a, b, bit)
            set_func(b, a, bit)

    bit_idx = 0
    total_bits = len(codewords) * 8
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        upward = ((right + 1) & 2) == 0
        for vert in range(size):
            r = (size - 1 - vert) if upward else vert
            for j in range(2):
                c = right - j
                if not func[r][c]:
                    dark = False
                    if bit_idx < total_bits:
                        dark = bool((codewords[bit_idx >> 3] >> (7 - (bit_idx & 7))) & 1)
                        bit_idx += 1
                    mod[r][c] = 1 if dark else 0
        right -= 2

    mask = 0
    for r in range(size):
        for c in range(size):
            if not func[r][c] and (r + c) % 2 == 0:
                mod[r][c] ^= 1

    fmt = _bch_format(0b01, mask)
    for i in range(6):
        mod[8][i] = (fmt >> (14 - i)) & 1
    mod[8][7] = (fmt >> 8) & 1
    mod[8][8] = (fmt >> 7) & 1
    mod[7][8] = (fmt >> 6) & 1
    for i in range(9, 15):
        mod[14 - i][8] = (fmt >> (14 - i)) & 1
    for i in range(8):
        mod[8][size - 1 - i] = (fmt >> i) & 1
    for i in range(8, 15):
        mod[size - 15 + i][8] = (fmt >> i) & 1
    mod[size - 8][8] = 1

    return mod


def qr_to_svg(text: str, quiet: int = 4, fg: str = "#0f172a", bg: str = "#ffffff") -> str:
    """Render any string (including EMVCo VietQR payloads) as a crisp offline SVG."""
    matrix = qr_matrix(text)
    size = len(matrix)
    total = size + quiet * 2
    paths = [
        f"M{c + quiet},{r + quiet}h1v1h-1z"
        for r in range(size)
        for c in range(size)
        if matrix[r][c]
    ]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'shape-rendering="crispEdges" role="img" aria-label="VietQR Code">'
        f'<rect width="{total}" height="{total}" fill="{bg}"/>'
        f'<path d="{"".join(paths)}" fill="{fg}"/>'
        f"</svg>"
    )


def generate_vietqr_svg(
    bank: str,
    account_no: str,
    amount: int | float | None = None,
    memo: str = "",
    to_card: bool = False,
    quiet: int = 4,
    fg: str = "#0f172a",
    bg: str = "#ffffff",
) -> str:
    """One-call helper: build EMVCo VietQR payload and render crisp SVG offline."""
    payload = generate_vietqr_payload(bank, account_no, amount=amount, memo=memo, to_card=to_card)
    return qr_to_svg(payload, quiet=quiet, fg=fg, bg=bg)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vietqr-emv",
        description="Zero-dependency EMVCo / Napas 247 VietQR payload & offline SVG QR generator.",
    )
    parser.add_argument("--bank", help="Bank short code (TCB, VCB, MB, ...) or 6-digit BIN")
    parser.add_argument("--account", help="Bank account number")
    parser.add_argument("--amount", type=int, default=None, help="Amount in VND (optional)")
    parser.add_argument("--memo", default="", help="Transfer description / purpose")
    parser.add_argument("--card", action="store_true", help="Use card transfer service code (QRIBFTTC)")
    parser.add_argument("--svg", default="", help="Write crisp offline SVG QR code to file path")
    parser.add_argument("--decode", default="", help="Decode an existing EMVCo VietQR string")
    parser.add_argument("--list-banks", action="store_true", help="List all 50+ supported Vietnamese banks")
    parser.add_argument("--verify", action="store_true", help="Print CRC verification status")
    args = parser.parse_args(argv)

    if args.list_banks:
        for code, (b, name) in sorted(BANK_BINS.items()):
            print(f"{code:<10} {b}  {name}")
        return 0

    if args.decode:
        import json

        print(json.dumps(decode_vietqr(args.decode), ensure_ascii=False, indent=2))
        return 0

    if not args.bank or not args.account:
        parser.error("--bank and --account are required unless using --decode or --list-banks")

    payload = generate_vietqr_payload(
        bank=args.bank,
        account_no=args.account,
        amount=args.amount,
        memo=args.memo,
        to_card=args.card,
    )
    print(payload)
    if args.svg:
        Path(args.svg).write_text(qr_to_svg(payload), encoding="utf-8")
        print(f"SVG_WRITTEN={args.svg}", file=sys.stderr)
    if args.verify:
        print(f"CRC_VALID={verify_vietqr_crc(payload)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
