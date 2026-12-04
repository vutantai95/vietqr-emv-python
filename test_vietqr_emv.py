"""Unit tests for vietqr_emv v1.2.0 (EMVCo / Napas 247 VietQR + Pure-Python Offline SVG QR)."""
from __future__ import annotations

import unittest

from vietqr_emv import (
    BANK_BINS,
    crc16_ccitt,
    decode_vietqr,
    generate_vietqr_payload,
    generate_vietqr_svg,
    parse_tlv,
    qr_matrix,
    resolve_bank_bin,
    sanitize_ascii,
    verify_vietqr_crc,
)


class TestVietQrEmv(unittest.TestCase):
    def test_bank_coverage_50_plus(self) -> None:
        self.assertGreaterEqual(len(BANK_BINS), 50)
        self.assertEqual(resolve_bank_bin("TCB"), "970407")
        self.assertEqual(resolve_bank_bin("TIMO"), "963388")
        self.assertEqual(resolve_bank_bin("CAKE"), "546034")
        self.assertEqual(resolve_bank_bin("HSBC"), "458761")

    def test_crc16_ccitt_standard_vector(self) -> None:
        self.assertEqual(crc16_ccitt(b"123456789"), "29B1")

    def test_dynamic_payload_roundtrip_and_decode(self) -> None:
        payload = generate_vietqr_payload(
            bank="TCB",
            account_no="1903 6495 3080 11",
            amount=49000,
            memo="Thanh toán VietBill Pro #01",
        )
        self.assertTrue(verify_vietqr_crc(payload))
        decoded = decode_vietqr(payload)
        self.assertTrue(decoded["crc_valid"])
        self.assertTrue(decoded["dynamic"])
        self.assertEqual(decoded["bank_bin"], "970407")
        self.assertEqual(decoded["bank_code"], "TCB")
        self.assertEqual(decoded["bank_name"], "Techcombank")
        self.assertEqual(decoded["account_no"], "19036495308011")
        self.assertEqual(decoded["amount"], 49000)
        self.assertEqual(decoded["memo"], "Thanh toan VietBill Pro #01")

    def test_static_payload_no_amount(self) -> None:
        payload = generate_vietqr_payload(bank="970436", account_no="0123456789")
        self.assertTrue(verify_vietqr_crc(payload))
        fields = parse_tlv(payload)
        self.assertEqual(fields["01"], "11")
        self.assertNotIn("54", fields)

    def test_corrupted_crc_fails(self) -> None:
        payload = generate_vietqr_payload(bank="MB", account_no="88889999", amount=100000)
        tampered = payload[:-1] + ("0" if payload[-1] != "0" else "1")
        self.assertFalse(verify_vietqr_crc(tampered))

    def test_sanitize_vietnamese_diacritics(self) -> None:
        self.assertEqual(sanitize_ascii("Tiền phòng tháng 12 - Đỗ Minh"), "Tien phong thang 12 - Do Minh")

    def test_unknown_bank_raises(self) -> None:
        with self.assertRaises(ValueError):
            resolve_bank_bin("UNKNOWN_BANK")

    def test_pure_python_svg_renderer(self) -> None:
        svg = generate_vietqr_svg(
            bank="TCB",
            account_no="19036495308011",
            amount=49000,
            memo="VietBulk Pro",
        )
        self.assertTrue(svg.startswith("<svg "))
        self.assertIn('shape-rendering="crispEdges"', svg)
        self.assertTrue(svg.endswith("</svg>"))

    def test_qr_matrix_dimensions(self) -> None:
        m = qr_matrix("00020101021238580010A000000727012800069704070114190364953080110208QRIBFTTA53037045405490005802VN62160812VietBulk Pro6304D2CB")
        self.assertEqual(len(m), 41)  # Version 6 = 41x41
        self.assertEqual(len(m[0]), 41)

    def test_all_bank_bins_are_valid_6_digit_codes(self) -> None:
        for code, (bin_code, _name) in BANK_BINS.items():
            self.assertTrue(bin_code.isdigit() and len(bin_code) == 6, f"Invalid BIN for {code}: {bin_code}")

    def test_large_amount_and_zero_amount_handling(self) -> None:
        big = generate_vietqr_payload(bank="VCB", account_no="0011001234567", amount=50000000, memo="Hop dong T12")
        self.assertTrue(verify_vietqr_crc(big))
        self.assertEqual(decode_vietqr(big)["amount"], 50000000)
        static_zero = generate_vietqr_payload(bank="VCB", account_no="0011001234567", amount=0)
        self.assertTrue(verify_vietqr_crc(static_zero))
        self.assertFalse(decode_vietqr(static_zero)["dynamic"])

    def test_vietnamese_diacritics_and_whitespace_normalization(self) -> None:
        payload = generate_vietqr_payload(
            bank="ACB",
            account_no=" 1234 5678 ",
            amount=150000,
            memo="Tiền điện nước phòng 302 - Đặng Ánh",
        )
        self.assertTrue(verify_vietqr_crc(payload))
        decoded = decode_vietqr(payload)
        self.assertEqual(decoded["account_no"], "12345678")
        self.assertIn("Tien dien nuoc", decoded["memo"])


if __name__ == "__main__":
    unittest.main()
