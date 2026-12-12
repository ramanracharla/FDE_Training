import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from service import create_invoice, get_address_by_invoice_id


class InvoiceServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.invoices_path = Path(self.temp_dir.name) / "invoices.json"
        self.invoices_path.write_text(
            json.dumps(
                [
                    {
                        "invoice_id": "INV-102",
                        "vendor_name": "XYZ Corp",
                        "amount": "142500",
                        "status": "PENDING",
                        "address": {
                            "street": "456 Oak Ave",
                            "city": "Los Angeles",
                            "state": "CA",
                            "zip": "90210",
                        },
                    }
                ]
            ),
            encoding="utf-8",
        )
        patcher = patch("service.INVOICES_PATH", self.invoices_path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_get_address_by_invoice_id(self) -> None:
        address = get_address_by_invoice_id("INV-102")

        self.assertEqual(address.city, "Los Angeles")
        self.assertEqual(address.zip, "90210")

    def test_get_address_rejects_empty_and_unknown_ids(self) -> None:
        with self.assertRaises(ValueError):
            get_address_by_invoice_id(" ")
        with self.assertRaises(LookupError):
            get_address_by_invoice_id("INV-999")

    def test_create_invoice_validates_and_persists(self) -> None:
        invoice_data = {
            "invoice_id": "INV-105",
            "vendor_name": "New Vendor",
            "amount": "35000",
            "status": "PENDING",
            "address": {
                "street": "9 Market St",
                "city": "Oakland",
                "state": "CA",
                "zip": "94607",
            },
        }

        created = create_invoice(invoice_data)

        self.assertEqual(created.invoice_id, "INV-105")
        self.assertEqual(len(json.loads(self.invoices_path.read_text(encoding="utf-8"))), 2)

    def test_create_invoice_rejects_invalid_amount_and_duplicate_id(self) -> None:
        invoice_data = {
            "invoice_id": "INV-102",
            "vendor_name": "New Vendor",
            "amount": "0",
            "status": "PENDING",
            "address": {
                "street": "9 Market St",
                "city": "Oakland",
                "state": "CA",
                "zip": "94607",
            },
        }

        with self.assertRaises(ValidationError):
            create_invoice(invoice_data)

        invoice_data["amount"] = "100"
        with self.assertRaises(ValueError):
            create_invoice(invoice_data)


if __name__ == "__main__":
    unittest.main()
