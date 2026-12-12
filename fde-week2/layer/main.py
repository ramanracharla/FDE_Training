import json

from models import Invoice
from service import create_invoice, get_address_by_invoice_id


def main() -> None:
    action = input("Choose an action (lookup/create): ").strip().lower()

    if action == "lookup":
        invoice_id = input("Invoice ID: ")
        address = get_address_by_invoice_id(invoice_id)
        print(json.dumps(address.model_dump(), indent=2))
    elif action == "create":
        invoice_data = json.loads(input("Invoice JSON: "))
        invoice = create_invoice(Invoice.model_validate(invoice_data))
        print(invoice.model_dump_json(indent=2))
    else:
        raise ValueError("action must be 'lookup' or 'create'")


if __name__ == "__main__":
    main()
