#!/usr/bin/env python3
"""Sweep the Areas Served footer block across every HTML file and replace it
with the new 55+ four-column variant that surfaces a representative slice of
the expanded city list. Existing 30-city footers and the city pages I just
generated are all normalised to the same block.
"""
from __future__ import annotations
import os
import re
import sys
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from safe_write import safe_write  # noqa: E402

# Different folders use different relative URL prefixes.
BLOG_PREFIX = "../"
ROOT_PREFIX = ""

FOOT_AREAS_TEMPLATE = """    <div class="foot-areas">
      <div class="foot-areas-head"><h5>Areas Served &middot; St. Louis Metro</h5><a href="{p}locations.html" class="foot-areas-all">View all 55+ locations &rarr;</a></div>
      <div class="foot-areas-cols">
        <ul><li class="foot-areas-h">North County</li><li><a href="{p}florissant-mo-attorney.html">Florissant</a></li><li><a href="{p}hazelwood-mo-attorney.html">Hazelwood</a></li><li><a href="{p}bellefontaine-neighbors-mo-attorney.html">Bellefontaine Neighbors</a></li><li><a href="{p}ferguson-mo-attorney.html">Ferguson</a></li><li><a href="{p}jennings-mo-attorney.html">Jennings</a></li><li><a href="{p}dellwood-mo-attorney.html">Dellwood</a></li><li><a href="{p}normandy-mo-attorney.html">Normandy</a></li><li><a href="{p}locations.html#north-county" class="foot-areas-more">&hellip;and 8 more</a></li></ul>
        <ul><li class="foot-areas-h">Mid &amp; West County</li><li><a href="{p}clayton-mo-attorney.html">Clayton</a></li><li><a href="{p}ladue-mo-attorney.html">Ladue</a></li><li><a href="{p}frontenac-mo-attorney.html">Frontenac</a></li><li><a href="{p}town-and-country-mo-attorney.html">Town &amp; Country</a></li><li><a href="{p}chesterfield-mo-attorney.html">Chesterfield</a></li><li><a href="{p}manchester-mo-attorney.html">Manchester</a></li><li><a href="{p}olivette-mo-attorney.html">Olivette</a></li><li><a href="{p}locations.html#mid-west" class="foot-areas-more">&hellip;and 9 more</a></li></ul>
        <ul><li class="foot-areas-h">South &amp; Southwest</li><li><a href="{p}kirkwood-mo-attorney.html">Kirkwood</a></li><li><a href="{p}webster-groves-mo-attorney.html">Webster Groves</a></li><li><a href="{p}crestwood-mo-attorney.html">Crestwood</a></li><li><a href="{p}sunset-hills-mo-attorney.html">Sunset Hills</a></li><li><a href="{p}affton-mo-attorney.html">Affton</a></li><li><a href="{p}eureka-mo-attorney.html">Eureka</a></li><li><a href="{p}valley-park-mo-attorney.html">Valley Park</a></li><li><a href="{p}locations.html#south" class="foot-areas-more">&hellip;and 3 more</a></li></ul>
        <ul><li class="foot-areas-h">St. Charles, Jefferson &amp; the City</li><li><a href="{p}st-louis-city-attorney.html">St. Louis City</a></li><li><a href="{p}st-charles-county-attorney.html">St. Charles County</a></li><li><a href="{p}jefferson-county-attorney.html">Jefferson County</a></li><li><a href="{p}st-peters-mo-attorney.html">St. Peters</a></li><li><a href="{p}ofallon-mo-attorney.html">O&rsquo;Fallon</a></li><li><a href="{p}arnold-mo-attorney.html">Arnold</a></li><li><a href="{p}festus-mo-attorney.html">Festus</a></li><li><a href="{p}locations.html#counties" class="foot-areas-more">&hellip;and 11 more</a></li></ul>
      </div>
    </div>
"""

# Find the existing foot-areas block (from <div class="foot-areas"> to its
# closing </div> that ends the block). The block always contains foot-areas-cols
# followed by </div> </div>.
FOOT_AREAS_RE = re.compile(
    r'(    )<div class="foot-areas">.*?</div>\s*</div>\s*\n',
    re.DOTALL,
)


def patch_file(path):
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()
    is_blog = "/blog/" in path.replace("\\", "/")
    prefix = BLOG_PREFIX if is_blog else ROOT_PREFIX
    new_block = FOOT_AREAS_TEMPLATE.format(p=prefix)
    n = 0
    def _sub(m):
        nonlocal n
        n += 1
        return new_block
    c2 = FOOT_AREAS_RE.sub(_sub, c, count=1)
    if n == 0:
        return False, "no foot-areas block matched"
    if c2 == c:
        return False, "no change"
    safe_write(path, c2, kind="html")
    return True, None


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    files += sorted(glob.glob(os.path.join(ROOT, "blog", "*.html")))
    patched = 0
    skipped = 0
    errors = []
    for p in files:
        ok, err = patch_file(p)
        if ok:
            patched += 1
        else:
            skipped += 1
            errors.append((os.path.basename(p), err))
    print(f"patched {patched} files; skipped {skipped}")
    if errors:
        print("\nSkipped files:")
        for n, e in errors[:30]:
            print(f"  {n}: {e}")


if __name__ == "__main__":
    main()
