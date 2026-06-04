import scrapy
from scrapy import Request
import json
import re
import subprocess
import os

categ_attributes = {
    'bencher': {
        'url': 'https://crates.io/api/v1/crates/bencher/reverse_dependencies?page={page}&per_page={per_page}',
        'per_page': 10,
    },
    'criterion': {
        'url': 'https://crates.io/api/v1/crates/criterion/reverse_dependencies?page={page}&per_page={per_page}',
        'per_page': 10,
    },
    'top': {
        'url': 'https://crates.io/api/v1/crates?page={page}&per_page={per_page}&sort=downloads',
        'per_page': 50,
    },
}

# crates.io requires a descriptive User-Agent identifying your crawler
# https://crates.io/policies#crawlers
CRAWLER_UA = "crate_crawler/1.0 (github.com/nataliepopescu/crate_crawler)"

class CratesSpider(scrapy.Spider):
    name = 'get-crates'
    crates = {}

    custom_settings = {
        'USER_AGENT': CRAWLER_UA,
        'DOWNLOAD_DELAY': 1, # crates.io asks for max 1 req/sec
        'RANDOMIZE_DOWNLOAD_DELAY': False,
        'AUTOTHROTTLE_ENABLED': False, # don't let autothrottle override our delay
    }

    def __init__(self, category='criterion', x='100', *args, **kwargs):
        super(CratesSpider, self).__init__(*args, **kwargs)
        self.category = category
        self.num = x
        self.url = categ_attributes[self.category].get('url')
        self.per_page = categ_attributes[self.category].get('per_page')
        self.total_page = int(int(x) / self.per_page) if int(x) % self.per_page == 0 else int(int(x) / self.per_page) + 1
        print("\n\n\n\n")
        print("total page: " + str(self.total_page))
        print("\n\n\n\n")
        self.outdir = "../" + self.category + "_" + self.num + "_dl_crates"
        subprocess.run(["mkdir", "-p", self.outdir])

    def start_requests(self):
        url = self.url
        for page in range(self.total_page):
            yield Request(
                self.url.format(page=page+1, per_page=self.per_page),
                callback=self.parse,
                headers={"User-Agent": CRAWLER_UA},
            )

    def parse(self, response):
        data = json.loads(response.body.decode('utf-8'))
        crates = {}

        if self.category in ("bencher", "criterion"):
            if 'dependencies' not in data or 'versions' not in data:
                print("Error: invalid json")
                return None

            for dep in data['dependencies']:
                crates[dep['version_id']] = {'download': dep['downloads']}
                print(dep['version_id'])

            for crate in data['versions']:
                crates[crate['id']].update({
                    "name": crate['crate'],
                    "version": crate['num'],
                    "dl_path": crate['dl_path'],
                })
        else:
            if 'crates' not in data:
                print("Error: invalid json")
                return None

            for crate in data['crates']:
                crates[crate['id']] = {
                    "name": crate['name'],
                    "version": crate['newest_version'],
                    "dl_path": "/api/v1/crates/" + crate['name'] + "/" + crate['newest_version'] + "/download",
                }

        self.crates.update(crates)
        #self.download(crates)

        # Yield download requests through Scrapy (inherits UA + rate limiting)
        for vid, crate in crates.items():
            yield Request(
                "https://crates.io" + crate['dl_path'],
                callback=self.save_crate,
                cb_kwargs={"name": crate['name'], "version": crate['version']},
                headers={"User-Agent": CRAWLER_UA},
            )

    def save_crate(self, response, name, version):
        # Save as {name}-{version}.crate, then extract
        filename = f"{name}-{version}.crate"
        filepath = os.path.join(self.outdir, filename)

        with open(filepath, 'wb') as f:
            f.write(response.body)

        subprocess.run(["tar", "-C", self.outdir, "-xf", filepath], check=True)
        os.remove(filepath)
        print(f"Downloaded and extracted: {name} {version}")

    #def download(self, crates):
    #    print("Start downloading!")
    #    newtopdir = "../" + self.category + "_" + self.num + "_dl_crates"
    #    subprocess.run(["mkdir", "-p", newtopdir])
    #    for vid, crate in crates.items():
    #        subprocess.run(["wget", "https://crates.io" + crate['dl_path']])
    #        subprocess.run(["tar", "-C", newtopdir, "-xf", "download"])
    #        subprocess.run(["rm", "-f", "download"])

