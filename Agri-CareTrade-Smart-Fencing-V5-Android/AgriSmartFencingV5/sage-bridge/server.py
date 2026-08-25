import json, os, urllib.parse
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Agri CareTrade Sage Bridge", version="5.0.0")

class BatchRequest(BaseModel):
    codes: list[str]


def env_json(name: str, default: dict | None = None) -> dict:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default or {}
    return json.loads(raw)


def dig(obj: Any, path: str, default=None):
    if not path:
        return obj
    cur = obj
    for part in path.split('.'):
        if isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except Exception:
                return default
        elif isinstance(cur, dict):
            if part not in cur:
                return default
            cur = cur[part]
        else:
            return default
    return cur


def first_record(payload: Any):
    if isinstance(payload, list):
        return payload[0] if payload else None
    if isinstance(payload, dict):
        for key in ("items", "value", "results", "data"):
            v = payload.get(key)
            if isinstance(v, list):
                return v[0] if v else None
        return payload
    return None


def now_iso():
    return datetime.now(timezone.utc).isoformat()


@app.get("/health")
def health():
    configured = bool(os.getenv("SAGE_PRODUCT_LOOKUP_TEMPLATE") and os.getenv("SAGE_HOLDINGS_TEMPLATE"))
    return {
        "ok": True,
        "message": "Agri Sage bridge is online" + (" and Sage endpoint templates are configured." if configured else "; Sage endpoint templates still need configured."),
        "sageConfigured": configured,
        "sageUpdated": now_iso(),
    }


async def fetch_json(client: httpx.AsyncClient, url: str):
    headers = env_json("SAGE_HEADERS_JSON")
    r = await client.get(url, headers=headers)
    if r.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Sage returned HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


@app.post("/api/sage/stock-batch")
async def stock_batch(req: BatchRequest):
    codes = list(dict.fromkeys([c.strip() for c in req.codes if c and c.strip()]))[:250]
    if not codes:
        return {"ok": True, "items": [], "sageUpdated": now_iso()}

    product_tpl = os.getenv("SAGE_PRODUCT_LOOKUP_TEMPLATE", "").strip()
    holdings_tpl = os.getenv("SAGE_HOLDINGS_TEMPLATE", "").strip()
    price_tpl = os.getenv("SAGE_PRICE_TEMPLATE", "").strip()
    if not product_tpl or not holdings_tpl:
        raise HTTPException(status_code=503, detail="Configure SAGE_PRODUCT_LOOKUP_TEMPLATE and SAGE_HOLDINGS_TEMPLATE on the bridge server.")

    # JSON field paths are configurable because Sage 200 API versions / account setups can differ.
    product_id_path = os.getenv("SAGE_PRODUCT_ID_PATH", "id")
    product_name_path = os.getenv("SAGE_PRODUCT_NAME_PATH", "name")
    free_path = os.getenv("SAGE_FREE_STOCK_PATH", "free_stock_available")
    on_order_path = os.getenv("SAGE_ON_ORDER_PATH", "quantity_on_order")
    qty_in_stock_path = os.getenv("SAGE_QTY_IN_STOCK_PATH", "quantity_in_stock")
    allocated_path = os.getenv("SAGE_ALLOCATED_PATH", "quantity_allocated")
    warehouse_path = os.getenv("SAGE_WAREHOUSE_PATH", "warehouse_name")
    price_path = os.getenv("SAGE_PRICE_PATH", "price")

    out = []
    timeout = httpx.Timeout(20.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        for code in codes:
            quoted = urllib.parse.quote(code, safe='')
            p_url = product_tpl.replace("{code}", quoted).replace("{raw_code}", code)
            p_payload = await fetch_json(client, p_url)
            product = first_record(p_payload)
            if not product:
                out.append({"code": code, "found": False})
                continue
            product_id = dig(product, product_id_path)
            if product_id is None:
                out.append({"code": code, "found": False, "message": "Product id not found in Sage response"})
                continue

            h_url = holdings_tpl.replace("{product_id}", str(product_id)).replace("{code}", quoted).replace("{raw_code}", code)
            h_payload = await fetch_json(client, h_url)
            holdings = h_payload if isinstance(h_payload, list) else h_payload.get("items") or h_payload.get("value") or h_payload.get("results") or [h_payload]
            holdings = [h for h in holdings if isinstance(h, dict)]

            free = sum(float(dig(h, free_path, 0) or 0) for h in holdings)
            on_order = sum(float(dig(h, on_order_path, 0) or 0) for h in holdings)
            qty_in_stock = sum(float(dig(h, qty_in_stock_path, 0) or 0) for h in holdings)
            allocated = sum(float(dig(h, allocated_path, 0) or 0) for h in holdings)
            warehouses = ", ".join(sorted({str(dig(h, warehouse_path, '') or '') for h in holdings if dig(h, warehouse_path, '')}))

            price = None
            if price_tpl:
                pr_url = price_tpl.replace("{product_id}", str(product_id)).replace("{code}", quoted).replace("{raw_code}", code)
                pr_payload = await fetch_json(client, pr_url)
                pr_record = first_record(pr_payload)
                if pr_record is not None:
                    raw_price = dig(pr_record, price_path)
                    if raw_price is not None:
                        price = float(raw_price)
            else:
                raw_price = dig(product, price_path)
                if raw_price is not None:
                    price = float(raw_price)

            out.append({
                "code": code,
                "found": True,
                "name": dig(product, product_name_path, ""),
                "productId": product_id,
                "freeStock": free,
                "onOrder": on_order,
                "quantityInStock": qty_in_stock,
                "allocated": allocated,
                "warehouse": warehouses,
                "salesPriceExVat": price,
            })

    return {"ok": True, "items": out, "sageUpdated": now_iso(), "source": "Sage 200"}
