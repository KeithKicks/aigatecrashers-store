# AI Gatecrashers Store

This is the static storefront for [aigatecrashers.com/store/](https://aigatecrashers.com/store/).

## Product page answers and structured data

`python3 scripts/add_product_answers.py` writes the "What is ...?" answer at the top of each product page, fills in the Product structured data (image, SKU, URL) and rebuilds the FAQ structured data from the FAQ shown on the page. Add a sentence for any new product to `ANSWERS` in that script, run it, then run `python3 scripts/gen_sitemap.py`.
