"""Copy reviewed Blender gallery exports into the website; run with gallery artifact directory."""
import json, shutil, sys
from pathlib import Path
source = Path(sys.argv[1]).resolve()
target = Path(__file__).resolve().parents[1] / 'public' / 'singapore-products'
target.mkdir(parents=True, exist_ok=True)
order = ['wafer-coin-collector', 'kopitiam-keycap-clicker', 'tutu-keychain', 'chope-marker', 'peranakan-coaster', 'iced-gem-biscuit-clicker', 'pineapple-tart-clicker', 'ang-ku-kueh-clicker', 'mini-dumpling-clicker']
copy = {
 'tutu-keychain': ('Tutu Keychain', 'A tiny scalloped kueh on its green leaf, now with a reinforced eyelet to carry a little Singapore everywhere.', 'Flat-back print · green to white at 3 mm. Add a metal keyring; strength and fit untested.'),
 'chope-marker': ('CHOPE Desk Marker', 'The familiar tissue packet, made into a playful desk marker inspired by Singapore’s seat-reserving custom.', 'For separate colours, open the 3MF in Bambu Studio and assign filaments to Packet body, CHOPE lettering and Tissue in the Objects list. For the STL parts ZIP, import all three files together as one object with multiple parts to keep them aligned.'),
 'peranakan-coaster': ('Peranakan Tile Coaster', 'An original floral pattern inspired by the decorative tiles of Singapore’s shophouses, in blue and warm ivory.', 'Flat-back print · colour change at 4 mm; heat and stability untested.'),
 'wafer-coin-collector': ('Ice Cream Wafer Coin Collector', 'A raspberry ice cream sandwich that holds your spare change. Sort $1, 50c, 20c and 10c coins into four labelled stacks and lift them out through the front cutouts.', 'Each well allows 0.40 mm clearance per side. Print base down at 100% scale. Optional colour changes at 4.4 and 25.6 mm. Coin fit has not been physically tested.'),
}
styles = '''<style>:root{--font-size-base:12px;--foreground:#253b35;--muted-foreground:#748071}*{box-sizing:border-box}body{margin:0;background:#fdfbf6;color:#253b35;font:11px/1.5 Arial,sans-serif}.btn{font:inherit;color:#405749;border:1px solid #d8ddd2;border-radius:5px;background:#f8f7f0;padding:6px 9px;cursor:pointer;min-height:32px}.btn:hover{background:#e8eddf}.btn:focus-visible{outline:2px solid #ad4939;outline-offset:2px}.text-small{font-size:10px}@media(pointer:coarse){.btn{min-height:44px}}@media(max-width:350px){.btn{padding:6px}}
</style>'''
products = {p['id']: p for p in json.loads((source / 'gallery-assets.json').read_text())}
generated_products = {}
for filename in ('product.json', 'iced-gem.json', 'pineapple-tart.json', 'ang-ku-kueh.json', 'mini-dumpling.json', 'shophouse.json', 'merlion.json'):
    clicker = json.loads((Path(__file__).parent / 'kopitiam-clicker' / filename).read_text())
    generated_products[clicker['id']] = clicker
drinks = json.loads((Path(__file__).parent / 'drink-keychains' / 'catalog.json').read_text())
order.extend(p['id'] for p in drinks)
generated_products.update({p['id']: p for p in drinks})
lamps = json.loads((Path(__file__).parent / 'mood-lamps' / 'catalog.json').read_text())
order.extend(p['id'] for p in lamps)
generated_products.update({p['id']: p for p in lamps})
order.extend(['shophouse-clicker', 'merlion-clicker'])
assert set(order) - generated_products.keys() <= products.keys(), 'Missing gallery exports'
catalog = []
for slug in order:
    if slug in generated_products:
        clicker = generated_products[slug]
        for key in ('stl', 'blend', 'preview', 'viewer', 'threemf', 'stlParts'):
            if key in clicker:
                assert (target.parent / clicker[key].lstrip('/')).is_file(), clicker[key]
        catalog.append(clicker)
        continue
    p = products[slug]
    folder = target / slug
    folder.mkdir(exist_ok=True)
    title, description, note = copy[slug]
    item = dict(id=slug, title=title, description=description, printNote=note,
                dimensions=p['dimensions'], status=p['status'], updated=slug in order[:3])
    for kind in ['stl', 'blend', 'preview']:
        if kind in p:
            src=Path(p[kind]);dest=folder/(slug+src.suffix)
            shutil.copy2(src,dest)
            item[kind]='/singapore-products/'+slug+'/'+dest.name
    fragment=(source/'embeds'/(slug+'.html')).read_text()
    wrapper='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title>'+styles+'</head><body>'+fragment+'</body></html>'
    (folder/'viewer.html').write_text(wrapper)
    item['viewer']='/singapore-products/'+slug+'/viewer.html'
    if slug == 'chope-marker':
        item.update(
            threemf='/singapore-products/chope-marker/chope-multipart.3mf',
            stlParts='/singapore-products/chope-marker/chope-stl-parts.zip',
            updated=True,
        )
    catalog.append(item)
(target/'catalog.json').write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n')
print('Synced',len(catalog),'products to',target)
