---
name: vietqr-emv-offline
description: Zero-dependency Pure Python skill to generate, decode, verify, and render EMVCo / Napas 247 VietQR payment QR codes as crisp offline SVGs for 57 Vietnamese banks without Pillow or external APIs.
---

# VietQR EMVCo Offline Skill (Pure Python)

Use `vietqr_emv.py` whenever a user needs to generate, decode, validate (CRC16-CCITT), or render Vietnamese bank transfer QR codes (EMVCo / Napas 247 standard) offline with zero external dependencies.

## Commands

### 1. Generate Dynamic VietQR Payload & Offline SVG
```bash
python vietqr_emv.py --bank TCB --account 19036495308011 --amount 49000 --memo "Thanh toan HD01" --svg invoice.svg --verify
```
- Automatically converts Vietnamese diacritics in `--memo` to Napas-safe ASCII.
- Writes a crisp vector SVG QR code verified scannable by Vietnamese banking apps without needing Pillow, qrcode, or external image APIs.

### 2. Decode & Verify Any Existing VietQR String
```bash
python vietqr_emv.py --decode "000201010212..."
```
- Outputs structured JSON with `crc_valid`, `dynamic`, `bank_bin`, `bank_code`, `bank_name`, `account_no`, `amount`, and `memo`.

### 3. List All 57 Supported Vietnamese Bank BINs
```bash
python vietqr_emv.py --list-banks
```

### 4. Python Library Import
```python
from vietqr_emv import generate_vietqr_payload, generate_vietqr_svg, decode_vietqr

svg = generate_vietqr_svg(bank="VCB", account_no="0123456789", amount=150000, memo="Don hang 102")
```
