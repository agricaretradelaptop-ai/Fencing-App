# Agri CareTrade Smart Fencing V5

V5 adds the live Sage 200 architecture to the V4.1 quote/PDF workflow.

## V5 additions
- Live Sage / Snapshot status at the top of the app
- Secure Sage Bridge URL setting stored on the Android device
- Test-connection button
- Refresh all fencing products from Sage
- Automatic Sage refresh of every product on a quote immediately before Submit Quote
- Live free stock
- Live quantity on purchase order
- Live selling price ex VAT, with 20% VAT added for customer prices
- Live quantity in stock and allocations supported by the bridge response
- Sage timestamp and data-source label shown on the quote and PDF
- If Sage is unavailable, the app can fall back to the embedded stock snapshot only after making that clear
- Existing PDF email submission to ben.glass@agricaretrade.com retained
- PDF keeps the complete products list and Products Needed Ordered section

## Secure design
`Android app → HTTPS Agri Sage Bridge → Sage 200 Standard API`

Sage credentials are never stored in the Android project or APK.

## Build Android app
Open this folder in Android Studio and build the APK/AAB. Package name remains `com.agricaretrade.fencing` and version is `5.0.0`.

## Connect Sage
See `sage-bridge/README.md`. Once the bridge is deployed, open **Sage Settings** in the app and enter its HTTPS address.
