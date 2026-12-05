# Nuvemshop Frete-Certo Cubagem & Contingência (NUVEMSHOP)

Automatiza o cálculo de cubagem real para evitar divergências de frete nos Correios/Melhor Envio e aplica contingência automática de transportadora quando o custo de frete excede 15% do valor do pedido, protegendo a margem líquida.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/nuvemshop/nuvemshop-frete-certo-cubagem-conting-ncia
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/nuvemshop/nuvemshop-frete-certo-cubagem-conting-ncia/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/nuvemshop/nuvemshop-frete-certo-cubagem-conting-ncia`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/nuvemshop-frete-certo-cubagem-conting-ncia/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
