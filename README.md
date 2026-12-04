# vietqr-emv — Zero-Dependency Pure Python VietQR (EMVCo / Napas 247) & Offline SVG QR Generator

Generate, decode, verify, and render **EMVCo / Napas 247 VietQR** payment QR codes in **pure Python** with **zero external dependencies** (no `Pillow`, no `qrcode`, no third-party API calls).

## Why `vietqr-emv`?
- **Zero Dependencies:** Only uses the Python Standard Library (`>= 3.9`).
- **50+ Vietnamese Banks Built-In:** Official SBV / Napas 247 6-digit BIN codes (Techcombank, Vietcombank, MB, BIDV, VietinBank, Agribank, ACB, VPBank, TPBank, Sacombank, VIB, HDBank, SHB, MSB, OCB, Timo, CAKE, Shinhan, HSBC, Viettel Money, VNPT Money, etc.).
- **Built-In Offline SVG QR Encoder:** Full ISO/IEC 18004 QR generator (GF(256) Reed-Solomon, Versions 1–10) outputs crisp SVG markup verified 100% scannable by OpenCV & Vietnamese banking apps.
- **EMVCo TLV Decoder & CRC16-CCITT Verifier:** Parse and validate existing VietQR payloads offline.

## Quick Start (Python)

```python
from vietqr_emv import generate_vietqr_payload, generate_vietqr_svg, decode_vietqr

# 1. Build dynamic VietQR payload string (auto-fills amount & transfer memo)
payload = generate_vietqr_payload(
    bank="TCB",
    account_no="19036495308011",
    amount=49000,
    memo="Thanh toán đơn #HD01",
)
print(payload)

# 2. Render crisp offline SVG QR code (zero dependencies!)
svg = generate_vietqr_svg(
    bank="TCB",
    account_no="19036495308011",
    amount=49000,
    memo="Thanh toán đơn #HD01",
)
with open("vietqr.svg", "w", encoding="utf-8") as f:
    f.write(svg)

# 3. Decode & verify any VietQR string
print(decode_vietqr(payload))
```

## CLI Usage

```bash
# Generate payload + save offline SVG + verify CRC16
python vietqr_emv.py --bank TCB --account 19036495308011 --amount 49000 --memo "Don HD01" --svg out.svg --verify

# Decode an existing VietQR string
python vietqr_emv.py --decode "000201010212..."

# List all 50+ supported Vietnamese banks
python vietqr_emv.py --list-banks
```

## Run Tests

```bash
python -m unittest discover -v
```

## AI Coding Agent Skill (`SKILL.md`)
Includes a ready-to-use `SKILL.md` manifest for Claude Code, Codex, Cursor, and OpenCode so coding agents can generate, verify, and render offline VietQR EMVCo SVGs for 57 Vietnamese banks with zero dependencies.

---

## Free Web Tools Built with `vietqr-emv` (PayDesk Studio)
Use our 100% browser-side, zero-backend web tools directly — powered by this exact offline EMVCo engine:
- **VietBulk QR** — Batch-generate rent/tuition/invoice VietQR slips from Excel + 1-click Zalo message copy.
- **VietBill Pro** — Vietnamese invoice & quote builder with dynamic VietQR + A4 PDF export.
- **VietQR Standee Studio** — Printable A5/A4 tabletop payment QR standee with shop Wi-Fi credentials.
- **CryptoInvoice & PayLink** — Global USDT/USDC/ETH/SOL/BTC freelance invoice & shareable PayLink generator.

> Built & maintained by **PayDesk Studio** (`vutantai95/paydesk-tools`).
> Support development (0% fee): Techcombank `1903 6495 3080 11` (VU TAN TAI) or USDT/BNB BEP20 `0x321aB75edeDc33670A886f48Bf0DB886b8fff7cB`.
