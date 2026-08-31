# TikTok Shop Affiliate — Carousel Generator

Genera 3 slide (1080x1920) in stile carosello virale per TikTok Shop Affiliate:

1. **Hook**: griglia 2x2 + testo grande bianco con bordo nero
2. **Proof**: foto singola pulita a schermo intero
3. **Feature & CTA**: foto prodotto/packaging + badge con spunta verde + CTA "Compra qua"

## Setup

```bash
pip install -r requirements.txt
python3 generate_sample_assets.py   # crea foto placeholder di test in assets/sample_images/
```

## Uso

```bash
python3 -m src.main --config config/config.json
```

Override da terminale (sovrascrivono il config.json):

```bash
python3 -m src.main --config config/config.json \
  --product-name "Sbiancante Denti LED" \
  --hook-text "MIGLIOR\nSBIANCANTE" \
  --claims "Sbiancante,Vegano,20 bustine,Senza perossido" \
  --cta-text "Compra qua" \
  --seed 42
```

Output: 3 file JPEG in `output/`, 1080x1920, senza metadati EXIF.

## Config (`config/config.json`)

- `product_name` — nome prodotto, usato anche per il prefisso dei file di output
- `slide1.hook_text` / `slide1.grid_images` — testo hook e 4 path immagini per la griglia
- `slide2.proof_image` — path foto risultato
- `slide3.packaging_image`, `slide3.claims`, `slide3.cta_text` — foto packaging, lista claim (checkmark aggiunto automaticamente), testo CTA
- `processing` — leggera variazione visiva (micro crop 1-3%, jitter luminosità/contrasto ±2%) e `strip_exif`
- `font` — path ai font (di default usa Liberation Sans Bold, metricamente compatibile con Arial, e Noto Color Emoji per le icone)
- `image_source` — `provider: "local"` (default, usa le tue foto) oppure `"unsplash"` per scaricare foto **con licenza regolare** tramite l'API ufficiale Unsplash (serve una API key gratuita: https://unsplash.com/developers)

## Sulle immagini

Questo tool **non include uno scraper** per Pinterest/Google Images. Scaricare in automatico foto altrui da questi servizi e ripubblicarle come contenuto tuo pone problemi di copyright e viola le policy TikTok sui contenuti non originali. Usa:

- le tue foto reali del prodotto/risultato (opzione consigliata per l'affiliate marketing), oppure
- l'integrazione Unsplash con la tua API key, che fornisce foto effettivamente licenziate per questo uso.

La pulizia EXIF e la micro-variazione di crop/luminosità sono pensate come buona igiene dei metadati e piccola varietà visiva tra caroselli diversi — non aggirano alcun sistema anti-duplicati: pubblica solo immagini di cui hai i diritti.

## Struttura

```
src/
  config.py          # dataclass + parsing config.json
  image_source.py     # sorgente immagini: locale o Unsplash API
  image_ops.py         # resize/crop-fill, micro-variazione, strip EXIF
  drawing_utils.py     # testo con bordo, badge arrotondati, emoji colorate
  slides.py             # composizione delle 3 slide
  main.py               # CLI
generate_sample_assets.py  # crea foto placeholder per i test
config/config.json          # config di esempio (wired ai placeholder)
```
