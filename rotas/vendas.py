import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import requests
from dotenv import find_dotenv, load_dotenv

# Garante que o pacote src/virtual_age seja encontrado mesmo sem 'pip install -e .'
ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from virtual_age.core.database import get_connection
from virtual_age.utils.postgres import save_dataframe

# =====================================================
# CONFIGURAÇÕES
# =====================================================
load_dotenv(find_dotenv())
TOKEN = os.getenv("TOKEN")

URL = "https://apitotvsmoda.bhan.com.br/api/totvsmoda/fiscal/v2/invoices/search"

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

GERAR_ARQUIVOS_DEBUG = False


# =====================================================
# LOG
# =====================================================
def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


# =====================================================
# PAYLOAD
# =====================================================
def make_payload(page: int = 1, pageSize: int = 100) -> Dict[str, Any]:
    return {
        "filter": {
            # "change": {
            #     "startDate": "2026-04-01T00:00:00.643Z",
            #     "endDate": "2026-04-30T23:59:59.643Z"
            # },
            "branchCodeList": [1, 2],
            "origin": "All",
            "operationCodeList": [
                111, 112, 151, 179, 551, 504, 505, 701, 702, 5100, 5101, 5102, 5103, 5104, 5105, 5106,
                5108, 5109, 5111, 5551, 5961, 5962, 5965, 5974, 5975, 7101,
                119, 120, 121, 154, 171, 172, 173, 182, 183, 208, 221, 222, 1201, 1202,
                1204, 1207, 1208, 2200, 2116, 2949
            ],
            "eletronicInvoiceStatusList": ["Authorized"],
            "startIssueDate": "2026-01-01T00:00:00Z",
            "endIssueDate": "2026-06-30T23:59:59Z"
        },
        "page": page,
        "pageSize": pageSize,
        "order": "invoiceCode",
        "expand": "eletronic,person,shippingCompany,items,salesOrder,payments"
    }


# =====================================================
# BUSCA PAGINADA
# =====================================================
def fetch_all_invoices() -> List[Dict[str, Any]]:
    all_items = []
    page = 1
    page_size = 100

    log("🚀 Iniciando ETL Fiscal Completo...")

    while True:
        payload = make_payload(page, page_size)
        log(f"   - Buscando página {page}...")
        response = requests.post(URL, headers=HEADERS, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()

        items = data.get("items", [])
        if not items:
            break

        all_items.extend(items)
        if len(items) < page_size:
            break

        page += 1

    log(f"✅ Total de notas encontradas: {len(all_items)}")
    return all_items


# =====================================================
# PROCESSAMENTO DE PRODUCTS
# =====================================================
def process_products(nf: Dict[str, Any]) -> List[Dict[str, Any]]:
    processed = []
    items = nf.get("items") or []

    if not items:
        processed.append({
            "Empresa": nf.get("branchCode"),
            "branchCnpj": nf.get("branchCnpj"),
            "invoiceCode": nf.get("invoiceCode"),
            "invoiceSequence": nf.get("invoiceSequence"),
            "SerialCode": nf.get("serialCode"),
            "IssueDate": nf.get("issueDate"),
            "ProductCode": None,
            "ProductName": None,
            "DealerCode": None,
            "Quantity": None,
            "UnitGrossValue": None,
            "UnitDiscountValue": nf.get("discountPercentage"),
            "UnitNetValue": nf.get("totalValue"),
            "GrossValue": nf.get("productValue"),
            "DiscountValue": nf.get("discountPercentage"),
            "NetValue": nf.get("totalValue"),
        })
    else:
        for item in items:
            for product in item.get("products", []):
                processed.append({
                    "Empresa": nf.get("branchCode"),
                    "branchCnpj": nf.get("branchCnpj"),
                    "invoiceCode": nf.get("invoiceCode"),
                    "invoiceSequence": nf.get("invoiceSequence"),
                    "SerialCode": nf.get("serialCode"),
                    "IssueDate": nf.get("issueDate"),
                    "ProductCode": product.get("productCode"),
                    "ProductName": product.get("productName"),
                    "DealerCode": product.get("dealerCode"),
                    "Quantity": product.get("quantity"),
                    "UnitGrossValue": product.get("unitGrossValue"),
                    "UnitDiscountValue": product.get("unitDiscountValue"),
                    "UnitNetValue": product.get("unitNetValue"),
                    "GrossValue": product.get("grossValue"),
                    "DiscountValue": product.get("discountValue"),
                    "NetValue": product.get("netValue"),
                })

    return processed


# =====================================================
# PROCESSAMENTO COMPLETO
# =====================================================
def process_all(items: List[Dict[str, Any]]) -> Dict[str, pd.DataFrame]:
    eletronic_list, person_list, shipping_list = [], [], []
    items_list, sales_list, payments_list = [], [], []
    products_list = []

    for nf in items:
        # ELETRONIC
        eletronic = nf.get("eletronic") or {}
        eletronic_list.append({
            "invoiceCode": nf.get("invoiceCode"),
            "Empresa": nf.get("branchCode"),
            "branchCnpj": nf.get("branchCnpj"),
            "invoiceSequence": nf.get("invoiceSequence"),
            "invoiceDate": nf.get("invoiceDate"),
            "operationCode": nf.get("operationCode"),
            "operationType": nf.get("operationType"),
            "operatioName": nf.get("operatioName"),
            "serie": nf.get("serialCode"),
            "exitTime": nf.get("exitTime"),
            "lastchangeDate": nf.get("lastchangeDate"),
            "totalValue": nf.get("totalValue"),
            "discountPercentage": nf.get("discountPercentage"),
            "productValue": nf.get("productValue"),
            "additionalValue": nf.get("additionalValue"),
            "shippingValue": nf.get("shippingValue"),
            "insuranceValue": nf.get("insuranceValue"),
            "ipiValue": nf.get("ipiValue"),
            "baseIcmsValue": nf.get("baseIcmsValue"),
            "icmsValue": nf.get("icmsValue"),
            "icmsSubStValue": nf.get("icmsSubStValue"),
            "terminalCode": nf.get("terminalCode"),
            "sellerCpf": nf.get("sellerCpf"),
            "accessKey": eletronic.get("accessKey"),
            "electronicInvoiceStatus": eletronic.get("electronicInvoiceStatus"),
            "receipt": eletronic.get("receipt"),
            "receivementDate": eletronic.get("receivementDate"),
            "disableProtocol": eletronic.get("disableProtocol"),
            "disableDate": eletronic.get("disableDate"),
        })

        # PERSON
        person = nf.get("person") or {}
        person_list.append({
            "Empresa": nf.get("branchCode"),
            "branchCnpj": nf.get("branchCnpj"),
            "invoiceCode": nf.get("invoiceCode"),
            "invoiceSequence": nf.get("invoiceSequence"),
            "Serie": nf.get("serialCode"),
            "IssueDate": nf.get("issueDate"),
            "PersonCode": person.get("personCode"),
            "PersonName": person.get("personName"),
            "PersonType": person.get("personType"),
            "CpfCnpj": person.get("personCpfCnpj"),
            "RG_IE": person.get("rgIe"),
            "Phone": person.get("foneNumber"),
            "Address": person.get("address"),
            "AddressNumber": person.get("addressNumber"),
            "Complement": person.get("complement"),
            "Neighborhood": person.get("neighborhood"),
            "City": person.get("city"),
            "State": person.get("stateAbbreviation"),
            "Cep": person.get("cep"),
        })

        # SHIPPING
        shipping = nf.get("shippingCompany") or {}
        shipping_list.append({
            "invoiceCode": nf.get("invoiceCode"),
            "Empresa": nf.get("branchCode"),
            "branchCnpj": nf.get("branchCnpj"),
            "ShippingCompanyCode": shipping.get("shippingCompanyCode"),
            "ShippingCompanyName": shipping.get("shippingCompanyName"),
            "FreightType": shipping.get("freightType"),
            "FreightValue": shipping.get("freightValue"),
            "CpfCnpj": shipping.get("cpfCnpj"),
            "City": shipping.get("cityName"),
            "State": shipping.get("stateAbbreviation"),
            "Cep": shipping.get("cep"),
            "PlaqueCode": shipping.get("plaqueCode"),
            "GrossWeight": shipping.get("grossWeight"),
            "NetWeight": shipping.get("netWeight"),
            "TrackingCode": shipping.get("trackingCode"),
        })

        # ITEMS
        for item in nf.get("items") or []:
            items_list.append({
                "invoiceCode": nf.get("invoiceCode"),
                "Empresa": nf.get("branchCode"),
                "ProductCode": item.get("code"),
                "ProductName": item.get("name"),
                "NCM": item.get("ncm"),
                "CFOP": item.get("cfop"),
                "MeasureUnit": item.get("measureUnit"),
                "Quantity": item.get("quantity"),
                "UnitGrossValue": item.get("unitGrossValue"),
                "UnitDiscountValue": item.get("unitDiscountValue"),
                "UnitNetValue": item.get("unitNetValue"),
                "GrossValue": item.get("grossValue"),
                "DiscountValue": item.get("discountValue"),
                "NetValue": item.get("netValue"),
                "FreightValue": item.get("freightValue"),
                "InsuranceValue": item.get("insuranceValue"),
                "AdditionalValue": item.get("additionalValue"),
            })

        # SALES ORDER
        for so in nf.get("salesOrder") or []:
            sales_list.append({
                "invoiceCode": nf.get("invoiceCode"),
                "Empresa": nf.get("branchCode"),
                "OrderCode": so.get("orderCode"),
                "OrderId": so.get("orderId"),
                "CustomerOrderCode": so.get("customerOrderCode"),
            })

        # PAYMENTS
        for pg in nf.get("payments") or []:
            card = pg.get("cardInformation") or {}
            payments_list.append({
                "invoiceCode": nf.get("invoiceCode"),
                "Empresa": nf.get("branchCode"),
                "PaymentValue": pg.get("paymentValue"),
                "Installment": pg.get("installment"),
                "DocumentType": pg.get("documentType"),
                "CardFlag": card.get("cardFlag"),
                "AuthorizationCode": card.get("authorizationCode"),
                "NSU": card.get("nsu"),
            })

        # PRODUCTS
        products_list.extend(process_products(nf))

    return {
        "totvs_moda_invoice_eletronics": pd.DataFrame(eletronic_list),
        "totvs_moda_invoice_persons": pd.DataFrame(person_list),
        "totvs_moda_invoice_shippings": pd.DataFrame(shipping_list),
        "totvs_moda_invoice_items": pd.DataFrame(items_list),
        "totvs_moda_invoice_sales_orders": pd.DataFrame(sales_list),
        "totvs_moda_invoice_payments": pd.DataFrame(payments_list),
        "totvs_moda_invoice_item_products": pd.DataFrame(products_list),
    }


# =====================================================
# EXECUÇÃO PRINCIPAL
# =====================================================
def run() -> int:
    invoices = fetch_all_invoices()

    if GERAR_ARQUIVOS_DEBUG:
        debug_file = f"debug_full_{datetime.now():%Y%m%d_%H%M%S}.json"
        with open(debug_file, "w", encoding="utf-8") as f:
            json.dump(invoices, f, ensure_ascii=False, indent=2)

    tabelas_df = process_all(invoices)

    if GERAR_ARQUIVOS_DEBUG:
        excel_file = f"fiscal_full_etl_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        with pd.ExcelWriter(excel_file, engine="xlsxwriter") as writer:
            for table_name, df in tabelas_df.items():
                df.to_excel(writer, index=False, sheet_name=table_name[:31])

    log("🗄️ Conectando ao PostgreSQL para gravar as tabelas fiscais...")
    conn = get_connection()
    total_linhas = 0

    try:
        for tabela, df in tabelas_df.items():
            gravadas = save_dataframe(
                conn=conn,
                df_raw=df,
                table_name=tabela,
                mode="keys",
                keys=["empresa", "invoice_code"],
            )
            total_linhas += gravadas
            log(f"   ✅ {tabela}: {gravadas} linhas gravadas")

        conn.commit()
        log(f"🎉 Carga fiscal concluída ({total_linhas} linhas no total).")
        return total_linhas
    except Exception:
        conn.rollback()
        log("❌ Falha ao gravar tabelas fiscais — rollback executado.")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    run()