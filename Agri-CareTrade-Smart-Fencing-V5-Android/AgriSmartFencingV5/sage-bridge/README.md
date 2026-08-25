# Agri Sage Bridge

This small server sits between the Android fencing app and Sage 200 Standard.

**Android app → HTTPS Agri Sage Bridge → Sage 200 API**

The Android APK stores only the bridge URL. Sage credentials, access tokens and tenant/account headers stay on the server.

## Endpoints used by V5

- `GET /health` — app connection test.
- `POST /api/sage/stock-batch` — accepts `{ "codes": ["W-FRSDURA180100", ...] }` and returns live free stock, quantity on order, quantity in stock, allocations and ex-VAT selling price.

## Setup

1. Deploy this folder to an HTTPS service such as Azure App Service, AWS, Render, Railway, or an internal Agri server reachable over HTTPS.
2. Create the environment values shown in `.env.example` using the exact Sage 200 Standard API endpoints and server-side authentication supplied for the Agri CareTrade Sage company.
3. Do **not** commit real Sage credentials to this project.
4. Run locally with `uvicorn server:app --host 0.0.0.0 --port 8080`.
5. In the V5 Android app, open **Sage Settings**, enter the public HTTPS bridge URL, save it, then tap **Test Connection**.

## Why endpoint templates are configurable

Sage API authentication, tenant/account configuration and enabled API version can differ. The bridge therefore does not hard-code account secrets or a guessed tenant URL. It exposes the field mapping V5 needs while letting the live Sage endpoints be configured on the server.
