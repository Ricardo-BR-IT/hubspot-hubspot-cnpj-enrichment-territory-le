# HubSpot CNPJ Enrichment & Territory Lead Router (HUBSPOT)

Instantly queries Brazil's Receita Federal via CNPJ on incoming HubSpot Company creation, fetches legal status, capital, and partner data, and deterministically routes leads to account executives using zip code and revenue matrices.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/hubspot/hubspot-hubspot-cnpj-enrichment-territory-le
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/hubspot/hubspot-hubspot-cnpj-enrichment-territory-le/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/hubspot/hubspot-hubspot-cnpj-enrichment-territory-le`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/hubspot-hubspot-cnpj-enrichment-territory-le/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
