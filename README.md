# Crate Crawler

## Requirements

python3

scrapy (python)

## Run

```sh
scrapy crawl -a category=top -a x=N get-crates
```

N will be rounded up by an order of 50 (i.e. if N=70, 100 crates will be downloaded).
