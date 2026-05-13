#!/usr/bin/env python3
"""SEO-optimize all 53 city pages, 4 county/hub pages, and locations.html.

For each page we:
  1) Replace <title> with a unique, city-specific structure (rotated across pages).
  2) Replace meta description / OG / Twitter description with city-specific copy.
  3) Add FAQPage JSON-LD (5 Q&A) into the existing @graph.
  4) Extend the LegalService/LocalBusiness node with priceRange,
     paymentAccepted, areaServed (city + county), serviceArea (GeoCircle),
     and availableService (3-4 entries tilted to the city's strongest practices).
  5) Insert a visible FAQ section in the body before the cta-section.
  6) Insert a "Nearby Cities" section before the cta-section.
  7) Insert a city-specific practice H2 line into the existing courts section
     ("[City] [practice tilt] in [County] County" hidden as a sub-eyebrow).
  8) Update sitemap.xml lastmod.

This script writes through tools/safe_write.safe_write so every change
is pre/post-validated.

Run:  python3 tools/seo_optimize_cities.py
"""
from __future__ import annotations
import json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from safe_write import safe_write  # type: ignore

TODAY = "2026-05-12"
DOMAIN = "https://www.davidnaumannlaw.com"

# ---------- per-city data ----------
# tilt categories:
#   pi          = personal injury heavy
#   criminal    = criminal/DWI/expungement heavy
#   dwi         = DWI specifically
#   estate      = estate planning heavy
#   workers     = workers' comp heavy
#   traffic     = traffic/CDL heavy
#   county_seat = courthouse city
#   urban       = St. Louis City / dense

# Each city's tilt determines:
#   - which practice areas the meta + FAQ + services lead with
#   - which FAQ practice questions get included

CITIES = {
    "affton":                {"name":"Affton","county":"St. Louis County","tilt":["pi","estate"],"distance":"about 25 minutes south of Florissant via I-270 and I-55","neighbors":["webster-groves","crestwood","sunset-hills","kirkwood"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"Affton sits in unincorporated St. Louis County, so there is no municipal court of its own; routine traffic citations are heard in the St. Louis County municipal divisions","title_style":1},
    "arnold":                {"name":"Arnold","county":"Jefferson County","tilt":["pi","workers","traffic"],"distance":"about 30 minutes south of Florissant via I-270 and I-55","neighbors":["imperial","fenton","festus","crystal-city"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The Arnold Municipal Court at City Hall handles ordinance violations","title_style":2},
    "ballwin":               {"name":"Ballwin","county":"St. Louis County","tilt":["estate","pi","traffic"],"distance":"about 35 minutes southwest of Florissant via I-270 and Manchester Road","neighbors":["manchester","chesterfield","wildwood","town-and-country"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Ballwin Municipal Court at City Hall handles ordinance violations","title_style":3},
    "bellefontaine-neighbors":{"name":"Bellefontaine Neighbors","county":"St. Louis County","tilt":["estate","traffic","pi"],"distance":"about 5 minutes south of Florissant on Lindbergh / U.S. 67","neighbors":["florissant","jennings","riverview","moline-acres"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Bellefontaine Neighbors Municipal Court at City Hall handles ordinance violations","title_style":4},
    "berkeley":              {"name":"Berkeley","county":"St. Louis County","tilt":["criminal","traffic","workers"],"distance":"about 8 minutes south of Florissant via Lindbergh","neighbors":["ferguson","hazelwood","st-ann","bridgeton"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Berkeley Municipal Court at City Hall handles ordinance violations","title_style":5},
    "black-jack":            {"name":"Black Jack","county":"St. Louis County","tilt":["estate","pi","traffic"],"distance":"about 10 minutes north of Florissant via U.S. 67","neighbors":["florissant","spanish-lake","ferguson","bellefontaine-neighbors"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Black Jack Municipal Court at City Hall handles ordinance violations","title_style":6},
    "brentwood":             {"name":"Brentwood","county":"St. Louis County","tilt":["pi","traffic","estate"],"distance":"about 20 minutes south of Florissant via I-170","neighbors":["clayton","richmond-heights","webster-groves","maplewood"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Brentwood Municipal Court at City Hall handles ordinance violations","title_style":1},
    "bridgeton":             {"name":"Bridgeton","county":"St. Louis County","tilt":["pi","workers","traffic"],"distance":"about 10 minutes west of Florissant via I-270","neighbors":["hazelwood","maryland-heights","st-ann","florissant"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Bridgeton Municipal Court at City Hall handles ordinance violations","title_style":2},
    "chesterfield":          {"name":"Chesterfield","county":"St. Louis County","tilt":["estate","pi","dwi"],"distance":"about 30 minutes west of Florissant via I-270 and I-64","neighbors":["ballwin","creve-coeur","town-and-country","wildwood"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Chesterfield Municipal Court at City Hall handles ordinance violations","title_style":3},
    "clayton":               {"name":"Clayton","county":"St. Louis County","tilt":["estate","pi","criminal"],"distance":"about 20 minutes south of Florissant via I-170","neighbors":["ladue","richmond-heights","brentwood","university-city"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Clayton Municipal Court handles ordinance violations","title_style":4},
    "cottleville":           {"name":"Cottleville","county":"St. Charles County","tilt":["estate","pi","traffic"],"distance":"about 30 minutes northwest of Florissant via I-70","neighbors":["st-peters","st-charles","ofallon","dardenne-prairie"],"court_seat":"St. Charles County Circuit Court at 300 North Second Street, St. Charles","muni":"The Cottleville Municipal Court at City Hall handles ordinance violations","title_style":5},
    "country-club-hills":    {"name":"Country Club Hills","county":"St. Louis County","tilt":["criminal","traffic","expunge"],"distance":"about 12 minutes south of Florissant via Lindbergh","neighbors":["pine-lawn","jennings","dellwood","ferguson"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Country Club Hills Municipal Court at City Hall handles ordinance violations","title_style":6},
    "crestwood":             {"name":"Crestwood","county":"St. Louis County","tilt":["pi","estate","traffic"],"distance":"about 25 minutes south of Florissant via I-270","neighbors":["sunset-hills","kirkwood","webster-groves","affton"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Crestwood Municipal Court at City Hall handles ordinance violations","title_style":1},
    "creve-coeur":           {"name":"Creve Coeur","county":"St. Louis County","tilt":["estate","pi","dwi"],"distance":"about 20 minutes southwest of Florissant via I-270","neighbors":["chesterfield","town-and-country","frontenac","olivette"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Creve Coeur Municipal Court at City Hall handles ordinance violations","title_style":2},
    "crystal-city":          {"name":"Crystal City","county":"Jefferson County","tilt":["pi","workers","estate"],"distance":"about 45 minutes south of Florissant via I-55","neighbors":["festus","herculaneum","pevely","de-soto"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The Crystal City Municipal Court at City Hall handles ordinance violations","title_style":3},
    "dardenne-prairie":      {"name":"Dardenne Prairie","county":"St. Charles County","tilt":["estate","pi","traffic"],"distance":"about 35 minutes northwest of Florissant via I-70","neighbors":["lake-saint-louis","ofallon","st-peters","wentzville"],"court_seat":"St. Charles County Circuit Court at 300 North Second Street, St. Charles","muni":"The Dardenne Prairie Municipal Court at City Hall handles ordinance violations","title_style":4},
    "de-soto":               {"name":"De Soto","county":"Jefferson County","tilt":["pi","estate","workers"],"distance":"about an hour south of Florissant via I-55 and Highway 21","neighbors":["festus","crystal-city","hillsboro","pevely"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The De Soto Municipal Court at City Hall handles ordinance violations","title_style":5},
    "dellwood":              {"name":"Dellwood","county":"St. Louis County","tilt":["criminal","traffic","workers"],"distance":"about 8 minutes south of Florissant via Chambers Road","neighbors":["ferguson","jennings","florissant","country-club-hills"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Dellwood Municipal Court at City Hall handles ordinance violations","title_style":6},
    "eureka":                {"name":"Eureka","county":"St. Louis County","tilt":["pi","traffic","estate"],"distance":"about 45 minutes southwest of Florissant via I-44","neighbors":["wildwood","valley-park","fenton","ballwin"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Eureka Municipal Court at City Hall handles ordinance violations","title_style":1},
    "fenton":                {"name":"Fenton","county":"St. Louis County","tilt":["workers","pi","traffic"],"distance":"about 30 minutes southwest of Florissant via I-270 and I-44","neighbors":["valley-park","sunset-hills","arnold","eureka"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Fenton Municipal Court at City Hall handles ordinance violations","title_style":2},
    "ferguson":              {"name":"Ferguson","county":"St. Louis County","tilt":["criminal","traffic","pi"],"distance":"about 10 minutes south of Florissant via West Florissant","neighbors":["florissant","dellwood","jennings","berkeley"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Ferguson Municipal Court at City Hall handles ordinance violations","title_style":3},
    "festus":                {"name":"Festus","county":"Jefferson County","tilt":["pi","workers","traffic"],"distance":"about 45 minutes south of Florissant via I-55","neighbors":["crystal-city","herculaneum","de-soto","pevely"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The Festus Municipal Court at City Hall handles ordinance violations","title_style":4},
    "florissant":            {"name":"Florissant","county":"St. Louis County","tilt":["pi","criminal","estate"],"distance":"home — our office is at 580 N. U.S. Highway 67, Suite 4","neighbors":["hazelwood","bellefontaine-neighbors","black-jack","ferguson"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Florissant Municipal Court at City Hall handles ordinance violations","title_style":5},
    "frontenac":             {"name":"Frontenac","county":"St. Louis County","tilt":["estate","pi","traffic"],"distance":"about 22 minutes south of Florissant via I-170","neighbors":["ladue","creve-coeur","clayton","town-and-country"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Frontenac Municipal Court at City Hall handles ordinance violations","title_style":6},
    "hazelwood":             {"name":"Hazelwood","county":"St. Louis County","tilt":["pi","traffic","dwi"],"distance":"about 5 minutes south of Florissant via U.S. 67","neighbors":["florissant","bridgeton","berkeley","st-ann"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Hazelwood Municipal Court at City Hall handles ordinance violations","title_style":1},
    "herculaneum":           {"name":"Herculaneum","county":"Jefferson County","tilt":["pi","workers","estate"],"distance":"about 40 minutes south of Florissant via I-55","neighbors":["pevely","crystal-city","festus","imperial"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The Herculaneum Municipal Court at City Hall handles ordinance violations","title_style":2},
    "hillsboro":             {"name":"Hillsboro","county":"Jefferson County","tilt":["county_seat","pi","estate"],"distance":"about 50 minutes south of Florissant via I-55 and Highway 21","neighbors":["de-soto","festus","arnold","imperial"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The Hillsboro Municipal Court at City Hall handles ordinance violations","title_style":3},
    "imperial":              {"name":"Imperial","county":"Jefferson County","tilt":["pi","workers","traffic"],"distance":"about 35 minutes south of Florissant via I-55","neighbors":["arnold","herculaneum","festus","pevely"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"Imperial is unincorporated; routine citations route through the Jefferson County Circuit Court system","title_style":4},
    "jennings":              {"name":"Jennings","county":"St. Louis County","tilt":["criminal","traffic","dwi"],"distance":"about 10 minutes south of Florissant via Lindbergh","neighbors":["ferguson","dellwood","pine-lawn","country-club-hills"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Jennings Municipal Court at City Hall handles ordinance violations","title_style":5},
    "kirkwood":              {"name":"Kirkwood","county":"St. Louis County","tilt":["estate","pi","dwi"],"distance":"about 25 minutes south of Florissant via I-270","neighbors":["webster-groves","crestwood","sunset-hills","des-peres"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Kirkwood Municipal Court at City Hall handles ordinance violations","title_style":6},
    "ladue":                 {"name":"Ladue","county":"St. Louis County","tilt":["estate","pi","traffic"],"distance":"about 22 minutes south of Florissant via I-170","neighbors":["clayton","frontenac","creve-coeur","olivette"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Ladue Municipal Court at City Hall handles ordinance violations","title_style":1},
    "lake-saint-louis":      {"name":"Lake Saint Louis","county":"St. Charles County","tilt":["estate","pi","dwi"],"distance":"about 40 minutes northwest of Florissant via I-70","neighbors":["wentzville","ofallon","dardenne-prairie","st-peters"],"court_seat":"St. Charles County Circuit Court at 300 North Second Street, St. Charles","muni":"The Lake Saint Louis Municipal Court at City Hall handles ordinance violations","title_style":2},
    "manchester":            {"name":"Manchester","county":"St. Louis County","tilt":["pi","estate","traffic"],"distance":"about 30 minutes southwest of Florissant via I-270","neighbors":["ballwin","ellisville","kirkwood","des-peres"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Manchester Municipal Court at City Hall handles ordinance violations","title_style":3},
    "maryland-heights":      {"name":"Maryland Heights","county":"St. Louis County","tilt":["pi","workers","traffic"],"distance":"about 15 minutes west of Florissant via I-270","neighbors":["bridgeton","creve-coeur","st-ann","overland"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Maryland Heights Municipal Court at City Hall handles ordinance violations","title_style":4},
    "moline-acres":          {"name":"Moline Acres","county":"St. Louis County","tilt":["criminal","traffic","expunge"],"distance":"about 12 minutes south of Florissant via Lindbergh","neighbors":["riverview","bellefontaine-neighbors","jennings","spanish-lake"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Moline Acres Municipal Court at City Hall handles ordinance violations","title_style":5},
    "normandy":              {"name":"Normandy","county":"St. Louis County","tilt":["criminal","dwi","traffic"],"distance":"about 15 minutes south of Florissant via I-170","neighbors":["pine-lawn","university-city","jennings","ferguson"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Normandy Municipal Court at City Hall handles ordinance violations","title_style":6},
    "ofallon":               {"name":"O'Fallon","county":"St. Charles County","tilt":["pi","estate","dwi"],"distance":"about 35 minutes northwest of Florissant via I-70","neighbors":["st-peters","wentzville","lake-saint-louis","dardenne-prairie"],"court_seat":"St. Charles County Circuit Court at 300 North Second Street, St. Charles","muni":"The O'Fallon Municipal Court at City Hall handles ordinance violations","title_style":1},
    "olivette":              {"name":"Olivette","county":"St. Louis County","tilt":["estate","pi","traffic"],"distance":"about 18 minutes south of Florissant via I-170","neighbors":["creve-coeur","university-city","ladue","clayton"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Olivette Municipal Court at City Hall handles ordinance violations","title_style":2},
    "overland":              {"name":"Overland","county":"St. Louis County","tilt":["traffic","criminal","pi"],"distance":"about 18 minutes south of Florissant via I-170","neighbors":["st-ann","maryland-heights","university-city","st-john"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Overland Municipal Court at City Hall handles ordinance violations","title_style":3},
    "pevely":                {"name":"Pevely","county":"Jefferson County","tilt":["pi","workers","traffic"],"distance":"about 40 minutes south of Florissant via I-55","neighbors":["herculaneum","crystal-city","festus","imperial"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The Pevely Municipal Court at City Hall handles ordinance violations","title_style":4},
    "pine-lawn":             {"name":"Pine Lawn","county":"St. Louis County","tilt":["criminal","traffic","expunge"],"distance":"about 15 minutes south of Florissant via Lindbergh","neighbors":["jennings","normandy","country-club-hills","wellston"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Pine Lawn Municipal Court at City Hall handles ordinance violations","title_style":5},
    "richmond-heights":      {"name":"Richmond Heights","county":"St. Louis County","tilt":["pi","estate","traffic"],"distance":"about 22 minutes south of Florissant via I-170","neighbors":["clayton","brentwood","maplewood","ladue"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Richmond Heights Municipal Court at City Hall handles ordinance violations","title_style":6},
    "riverview":             {"name":"Riverview","county":"St. Louis County","tilt":["criminal","traffic","estate"],"distance":"about 10 minutes south of Florissant via Riverview Drive","neighbors":["bellefontaine-neighbors","moline-acres","spanish-lake","jennings"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Riverview Municipal Court at City Hall handles ordinance violations","title_style":1},
    "spanish-lake":          {"name":"Spanish Lake","county":"St. Louis County","tilt":["pi","estate","traffic"],"distance":"about 8 minutes east of Florissant via Bellefontaine Road","neighbors":["bellefontaine-neighbors","black-jack","florissant","riverview"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"Spanish Lake is unincorporated; routine citations route through the St. Louis County municipal divisions","title_style":2},
    "st-ann":                {"name":"St. Ann","county":"St. Louis County","tilt":["traffic","criminal","workers"],"distance":"about 15 minutes southwest of Florissant via I-270","neighbors":["overland","bridgeton","maryland-heights","st-john"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The St. Ann Municipal Court at City Hall handles ordinance violations","title_style":3},
    "st-peters":             {"name":"St. Peters","county":"St. Charles County","tilt":["pi","estate","traffic"],"distance":"about 30 minutes northwest of Florissant via I-70","neighbors":["ofallon","cottleville","st-charles","dardenne-prairie"],"court_seat":"St. Charles County Circuit Court at 300 North Second Street, St. Charles","muni":"The St. Peters Municipal Court at City Hall handles ordinance violations","title_style":4},
    "sunset-hills":          {"name":"Sunset Hills","county":"St. Louis County","tilt":["estate","pi","traffic"],"distance":"about 28 minutes south of Florissant via I-270","neighbors":["crestwood","kirkwood","fenton","des-peres"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Sunset Hills Municipal Court at City Hall handles ordinance violations","title_style":5},
    "town-and-country":      {"name":"Town and Country","county":"St. Louis County","tilt":["estate","pi","dwi"],"distance":"about 28 minutes southwest of Florissant via I-270","neighbors":["chesterfield","frontenac","creve-coeur","ballwin"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Town and Country Municipal Court at City Hall handles ordinance violations","title_style":6},
    "university-city":       {"name":"University City","county":"St. Louis County","tilt":["criminal","pi","estate"],"distance":"about 20 minutes south of Florissant via I-170","neighbors":["clayton","olivette","normandy","richmond-heights"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The University City Municipal Court at City Hall handles ordinance violations","title_style":1},
    "valley-park":           {"name":"Valley Park","county":"St. Louis County","tilt":["pi","workers","traffic"],"distance":"about 30 minutes southwest of Florissant via I-270 and I-44","neighbors":["fenton","manchester","eureka","ballwin"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Valley Park Municipal Court at City Hall handles ordinance violations","title_style":2},
    "webster-groves":        {"name":"Webster Groves","county":"St. Louis County","tilt":["estate","pi","dwi"],"distance":"about 25 minutes south of Florissant via I-170 and I-44","neighbors":["kirkwood","crestwood","brentwood","richmond-heights"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Webster Groves Municipal Court at City Hall handles ordinance violations","title_style":3},
    "wentzville":            {"name":"Wentzville","county":"St. Charles County","tilt":["workers","traffic","pi"],"distance":"about 45 minutes northwest of Florissant via I-70","neighbors":["lake-saint-louis","ofallon","dardenne-prairie","st-peters"],"court_seat":"St. Charles County Circuit Court at 300 North Second Street, St. Charles","muni":"The Wentzville Municipal Court at City Hall handles ordinance violations","title_style":4},
    "wildwood":              {"name":"Wildwood","county":"St. Louis County","tilt":["estate","pi","traffic"],"distance":"about 40 minutes west of Florissant via I-270 and Manchester Road","neighbors":["chesterfield","eureka","ballwin","ellisville"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"The Wildwood Municipal Court at City Hall handles ordinance violations","title_style":5},
}

# County / hub pages (slug, file, name, area name)
HUBS = {
    "st-louis-county-lawyer": {"name":"St. Louis County","county":"St. Louis County","tilt":["pi","criminal","estate"],"distance":"served from our Florissant office in north St. Louis County","neighbors":["clayton","kirkwood","chesterfield","ferguson","university-city"],"court_seat":"St. Louis County Circuit Court at 105 South Central Avenue, Clayton","muni":"Each of the 80+ municipalities in St. Louis County operates its own municipal court for ordinance violations","title_style":1,"is_hub":True,"hub_kind":"County"},
    "st-charles-county-attorney":{"name":"St. Charles County","county":"St. Charles County","tilt":["pi","estate","dwi"],"distance":"about 30 to 45 minutes northwest of Florissant via I-70","neighbors":["st-peters","ofallon","wentzville","lake-saint-louis","cottleville"],"court_seat":"St. Charles County Circuit Court at 300 North Second Street, St. Charles","muni":"The municipal courts in St. Peters, O'Fallon, Wentzville, and St. Charles handle ordinance violations","title_style":2,"is_hub":True,"hub_kind":"County"},
    "jefferson-county-attorney":{"name":"Jefferson County","county":"Jefferson County","tilt":["pi","workers","criminal"],"distance":"about 30 to 60 minutes south of Florissant via I-55","neighbors":["arnold","imperial","festus","hillsboro","de-soto"],"court_seat":"Jefferson County Circuit Court at 300 Main Street, Hillsboro","muni":"The municipal courts in Arnold, Festus, De Soto, and Hillsboro handle ordinance violations","title_style":3,"is_hub":True,"hub_kind":"County"},
    "st-louis-city-attorney":{"name":"St. Louis City","county":"the City of St. Louis","tilt":["criminal","pi","traffic"],"distance":"about 20 minutes south of Florissant via I-170","neighbors":["clayton","university-city","richmond-heights","brentwood"],"court_seat":"22nd Judicial Circuit Court at the Carnahan Courthouse, 1114 Market Street, St. Louis","muni":"The St. Louis Municipal Court at the Civil Courts Building handles ordinance violations","title_style":4,"is_hub":True,"hub_kind":"City"},
}

# ---------- title rotation ----------
TITLE_STYLES = {
    1: lambda c: f"{c['name']} Personal Injury &amp; Criminal Defense Attorney | David Naumann",
    2: lambda c: f"{c['name']}, MO Lawyer — Personal Injury, DWI, Estate Planning | Naumann",
    3: lambda c: f"Attorney in {c['name']}, Missouri — David Naumann &amp; Associates",
    4: lambda c: f"{c['name']} DWI Defense, Personal Injury &amp; Workers&rsquo; Comp Lawyer",
    5: lambda c: f"{c['county']} Lawyer Serving {c['name']} | David Naumann &amp; Associates",
    6: lambda c: f"{c['name']}, MO Personal Injury Attorney · Criminal · DWI · Free Consult",
}

# Hub titles (style independent)
HUB_TITLES = {
    "st-louis-county-lawyer": "St. Louis County Personal Injury &amp; Criminal Defense Attorney",
    "st-charles-county-attorney": "St. Charles County Lawyer — PI, Estate Planning, DWI | Naumann",
    "jefferson-county-attorney": "Jefferson County Personal Injury &amp; Workers&rsquo; Comp Attorney",
    "st-louis-city-attorney": "St. Louis City Criminal Defense &amp; Personal Injury Lawyer",
}

# ---------- meta description rotation ----------
PI_DESC = "personal injury (no fee unless we recover), car accidents, wrongful death"
CRIM_DESC = "criminal defense, DWI, expungement"
EST_DESC = "estate planning, wills, trusts, probate"
WC_DESC = "workers&rsquo; compensation and injury at work"
TRAF_DESC = "traffic, CDL violations, license restoration"
DWI_DESC = "DWI defense and the 15-day license rule"

DESC_BANK = {
    "pi":       "personal injury, car &amp; truck accidents, wrongful death",
    "criminal": "criminal defense, expungement, license restoration",
    "dwi":      "DWI defense, traffic, license issues",
    "estate":   "estate planning, wills, trusts, beneficiary deeds, probate",
    "workers":  "workers&rsquo; compensation and on-the-job injury claims",
    "traffic":  "traffic tickets, CDL violations, careless driving",
    "expunge":  "expungement of eligible Missouri convictions",
    "county_seat": "litigation at the county courthouse",
}

MD_STYLES = {
    0: lambda name, county, areas: f"{name}, MO attorney — {areas}. Florissant office, 49 years of practice. Free consultation. Call (314) 831-9350.",
    1: lambda name, county, areas: f"Florissant-based lawyer serving {name}, Missouri residents and businesses. {areas[0].upper() + areas[1:]}. Same-day reply. Call (314) 831-9350.",
    2: lambda name, county, areas: f"Lawyer for {name}, MO. {areas[0].upper() + areas[1:]}. Phone &amp; video consults available; in-person at our Florissant office. Free consultation: (314) 831-9350.",
    3: lambda name, county, areas: f"{name} attorney — {areas}. Personal injury on contingency; flat or hourly for criminal &amp; estate. {county} Circuit Court. (314) 831-9350.",
    4: lambda name, county, areas: f"David Naumann &amp; Associates serves {name}, Missouri. {areas[0].upper() + areas[1:]}. 49 years out of the same Florissant office. Free consult: (314) 831-9350.",
    5: lambda name, county, areas: f"Counsel for {name}, MO — {areas}. {county}. Florissant office, free initial consultation, calls returned same day. (314) 831-9350.",
}

def pick_description(slug: str, c: dict, idx: int) -> str:
    tilts = c["tilt"][:3]
    parts = []
    for t in tilts:
        d = DESC_BANK.get(t)
        if d and d not in parts:
            parts.append(d)
    while len(parts) < 3:
        for fallback in ("pi","criminal","estate","workers","traffic","dwi"):
            d = DESC_BANK[fallback]
            if d not in parts:
                parts.append(d); break
    areas = ", ".join(parts[:3])
    return MD_STYLES[idx % 6](c["name"], c["county"], areas)


# ---------- FAQ generation ----------
def faq_for(slug: str, c: dict) -> list[dict]:
    """Return 5 Q&A dicts for the city."""
    name = c["name"]
    county = c["county"]
    seat = c["court_seat"]
    distance = c["distance"]
    tilts = c["tilt"]

    # City-specific questions (3)
    qs = []
    qs.append({
        "q": f"What court handles felony cases for {name} residents?",
        "a": f"Felony charges originating in {name} are filed in the {seat}. Initial appearances, preliminary hearings, and bond review are heard there before the case is assigned to a trial division. We appear in {county} regularly."
    })

    if c.get("is_hub"):
        qs.append({
            "q": f"Where are ordinance violations heard in {name}?",
            "a": f"{c['muni']}. Routine traffic citations, careless-driving tickets, and minor city-code matters are decided at the municipal level rather than at the {county} Circuit Court."
        })
    else:
        qs.append({
            "q": f"Where is {name}&rsquo;s municipal court located?",
            "a": f"{c['muni']}. Speeding citations, careless-and-imprudent tickets, accident citations, and minor ordinance matters are heard there rather than at the {county} Circuit Court."
        })

    qs.append({
        "q": f"How far is your office from {name}?",
        "a": f"Our office at 580 N. U.S. Highway 67, Suite 4 in Florissant is {distance}. Many {name} clients meet us in person; others handle the entire matter by phone and video, with in-home signings available for estate planning."
    })

    # Practice-specific questions (2) keyed to tilt
    practice_qs = practice_question_pool(name, tilts, county=county, seat=seat)
    qs.extend(practice_qs[:2])

    return qs


def practice_question_pool(city_name: str, tilts: list[str], county: str = "the county", seat: str = "the county courthouse") -> list[dict]:
    """Return ordered practice questions matching the city's tilts."""
    pool = []
    seen = set()

    def add(key, q, a):
        if key in seen: return
        seen.add(key); pool.append({"q": q, "a": a})

    for t in tilts:
        if t == "dwi":
            add("dwi15", "What is Missouri&rsquo;s 15-day DWI rule?",
                "After a Missouri DWI arrest, the Department of Revenue suspends your license unless you request an administrative hearing within 15 days. The criminal case and the license proceeding run on separate tracks and both deadlines matter (RSMo §577.020 to §577.041).")
            add("dwicall", f"How quickly should I call a lawyer after a DWI arrest in {city_name}?",
                "Within 15 days — that is the deadline to preserve your administrative license appeal. Earlier is better. We file the hearing request, obtain the arrest paperwork, and start on the criminal case at the same time.")
        elif t == "estate":
            add("benef", "What is a Missouri beneficiary deed?",
                "A beneficiary deed under RSMo §461.025 lets a Missouri homeowner name who receives the property on death, outside probate. It is one of the most cost-effective planning tools available and is signed and recorded with the recorder of deeds.")
            add("probate", f"Does my {city_name} home have to go through probate?",
                "Not if it is properly titled — joint tenancy, trust ownership, or a recorded beneficiary deed all keep the home out of probate. We review the deed at the first meeting and recommend the smallest plan that achieves the goal.")
            add("trustvwill", "Do I need a trust or just a will?",
                "Most working families do not need a trust. A short will, durable powers of attorney for finances and healthcare, and where there is a home, a beneficiary deed, cover the standard situation. We say so when that is the case.")
        elif t == "pi":
            add("sol", "What is the statute of limitations for a Missouri car accident?",
                "Five years from the date of the accident for injury to a person (RSMo §516.120). Wrongful death is three years from the date of death (RSMo §537.100). Earlier action almost always produces a better result — evidence and witness memory fade.")
            add("contingency", f"Do you accept {city_name} injury cases on a contingency-fee basis?",
                "Yes. Personal injury and wrongful death cases are handled on contingency — you pay a fee only if we recover money on your behalf. The initial consultation is free.")
        elif t == "workers":
            add("wcdeadline", "How long do I have to file a workers&rsquo; comp claim in Missouri?",
                "You must notify your employer within 30 days of the injury and file a claim within two years (three if the employer fails to file a Report of Injury) under RSMo §287.430. Late notice can defeat an otherwise strong claim.")
            add("wcdoctor", "Can my employer pick my workers&rsquo; comp doctor?",
                "Yes — under Missouri workers&rsquo; comp the employer / insurer chooses the authorized treating physician (RSMo §287.140). If treatment is unreasonable or denied, the Division of Workers&rsquo; Compensation can order a change.")
        elif t == "traffic":
            add("ptsrule", "What does a Missouri speeding ticket cost in license points?",
                "Most speeding tickets in Missouri add 2 to 3 points to your license depending on the road type and speed over the limit (RSMo §302.302). Eight points in 18 months triggers a suspension. We typically negotiate a point-free disposition.")
            add("cdl", "I have a CDL — does a non-moving ordinance still protect me?",
                "Federal CDL rules (49 CFR §383.5) restrict the use of certain ordinance dispositions to mask moving violations. We handle CDL cases differently and aim for a true non-moving outcome rather than a masking arrangement.")
        elif t == "criminal":
            add("expunge", f"Can my {city_name} criminal case be expunged?",
                "Many Missouri misdemeanors and a meaningful list of felonies are now expungeable under RSMo §610.140, with waiting periods that begin after sentence completion. We screen eligibility on the first call.")
            add("sis", "What is a suspended imposition of sentence in Missouri?",
                "An SIS under RSMo §557.011 means the court accepts a guilty plea but does not enter a conviction if probation is completed. Done properly it preserves the record from showing a conviction for most purposes.")
        elif t == "expunge":
            add("expunge2", "What does Missouri&rsquo;s expanded expungement statute cover?",
                "RSMo §610.140, as expanded in 2018 and refined since, covers most non-violent misdemeanors and a defined list of felonies after waiting periods (one year for ordinance/minor traffic, three years for misdemeanors, seven years for eligible felonies).")
        elif t == "county_seat":
            add("seat", f"Why does {city_name} matter for {county} cases?",
                f"{city_name} is the seat of {county} — the {seat.split(' at ')[-1] if ' at ' in seat else seat} sits there. Felony cases, contested civil matters, dissolution, and probate from across the county are filed at that courthouse.")
        elif t == "urban":
            add("city22", "Where is St. Louis City&rsquo;s Circuit Court?",
                "The 22nd Judicial Circuit sits at the Carnahan Courthouse, 1114 Market Street, St. Louis, MO 63101 for civil and criminal divisions. The municipal court is in the Civil Courts Building at 10 N. Tucker.")

    # Always fall back to PI SOL + estate beneficiary if pool is too short
    add("solbackup", "What is the statute of limitations for a Missouri car accident?",
        "Five years from the date of the accident for personal injury (RSMo §516.120). Three years for wrongful death (RSMo §537.100). Property damage is also five years. Evidence preservation matters in the first weeks.")
    add("benefbackup", "What is a Missouri beneficiary deed?",
        "A beneficiary deed under RSMo §461.025 names who inherits a Missouri home on death, outside probate. It is signed by the owner, recorded with the recorder of deeds, and revocable during life.")
    add("contactbackup", "Do I need to come to your Florissant office?",
        "No. Many matters are handled entirely by phone and video; we come to you for in-home estate planning signings when that makes sense. The Florissant office at 580 N. U.S. Hwy 67, Ste. 4 is open for in-person meetings as well.")

    return pool


# ---------- helpers ----------
def html_escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def text_escape_json(s: str) -> str:
    """Strip HTML entities for use inside JSON strings (use plain text)."""
    return (s.replace("&middot;", "·")
             .replace("&mdash;", "—").replace("&ndash;", "–")
             .replace("&amp;", "&").replace("&rsquo;", "’")
             .replace("&ldquo;", "“").replace("&rdquo;", "”")
             .replace("&sect;", "§").replace("&ntilde;", "ñ"))


# ---------- service availability for schema ----------
SERVICE_URLS = {
    "pi": ("Personal Injury Law", "personal-injury-lawyer-missouri.html"),
    "car": ("Car Accident Representation", "car-accident-lawyer-missouri.html"),
    "truck": ("Truck Accident Representation", "truck-accident-lawyer-missouri.html"),
    "wd": ("Wrongful Death Representation", "wrongful-death-attorney-missouri.html"),
    "criminal": ("Criminal Defense", "criminal-defense-lawyer-missouri.html"),
    "dwi": ("DWI / DUI Defense", "dwi-lawyer-missouri.html"),
    "workers": ("Workers&rsquo; Compensation", "workers-comp-lawyer-missouri.html"),
    "traffic": ("Traffic Tickets &amp; CDL Defense", "traffic-ticket-lawyer-missouri.html"),
    "expunge": ("Expungement", "expungement-lawyer-missouri.html"),
    "license": ("License Restoration", "license-restoration-missouri.html"),
    "estate": ("Estate Planning, Wills &amp; Trusts", "estate-planning-lawyer-missouri.html"),
}

def services_for(c: dict) -> list[tuple[str, str]]:
    """Return (label, url) pairs for the city's strongest practice tilts."""
    tilts = c["tilt"]
    out = []
    seen = set()
    def add(key):
        if key in seen or key not in SERVICE_URLS: return
        seen.add(key); out.append(SERVICE_URLS[key])

    tilt_map = {
        "pi": ["pi","car","wd"],
        "criminal": ["criminal","expunge"],
        "dwi": ["dwi","license"],
        "estate": ["estate"],
        "workers": ["workers"],
        "traffic": ["traffic","license"],
        "expunge": ["expunge","criminal"],
    }
    for t in tilts:
        for k in tilt_map.get(t, []):
            add(k)
    # Always include PI + criminal as anchors if not yet present and slots open
    for fb in ("pi","criminal","estate"):
        if len(out) >= 5: break
        add(fb)
    return out[:5]


# ---------- HTML transforms ----------
TITLE_RE = re.compile(r"<title>.*?</title>", re.DOTALL)
META_DESC_RE = re.compile(r'<meta\s+name="description"\s+content="[^"]*"\s*>', re.IGNORECASE)
OG_DESC_RE = re.compile(r'<meta\s+property="og:description"\s+content="[^"]*"\s*>', re.IGNORECASE)
OG_TITLE_RE = re.compile(r'<meta\s+property="og:title"\s+content="[^"]*"\s*>', re.IGNORECASE)
TW_DESC_RE = re.compile(r'<meta\s+name="twitter:description"\s+content="[^"]*"\s*>', re.IGNORECASE)
TW_TITLE_RE = re.compile(r'<meta\s+name="twitter:title"\s+content="[^"]*"\s*>', re.IGNORECASE)

SCRIPT_LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL)


def build_faq_jsonld(slug: str, faqs: list[dict], page_filename: str | None = None) -> dict:
    fname = page_filename or f"{slug}.html"
    return {
        "@type": "FAQPage",
        "@id": f"{DOMAIN}/{fname}#faq",
        "mainEntity": [
            {
                "@type": "Question",
                "name": text_escape_json(html_escape_back(q["q"])),
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": text_escape_json(html_escape_back(q["a"]))
                }
            } for q in faqs
        ]
    }

def html_escape_back(s: str) -> str:
    """Reverse-decode minor HTML entities to plain text for JSON-LD use."""
    return s

def build_service_jsonld(slug: str, c: dict) -> dict:
    """Service block with availableService array."""
    services = services_for(c)
    available = []
    for label, url in services:
        plain_label = text_escape_json(label).replace("&", "and")
        available.append({
            "@type": "Service",
            "name": f"{plain_label} in {c['name']}, MO",
            "provider": {"@id": f"{DOMAIN}/{slug}.html#firm"},
            "areaServed": {"@type": "City", "name": f"{c['name']}, Missouri"},
            "url": f"{DOMAIN}/{url}"
        })
    return {
        "@type": "OfferCatalog",
        "@id": f"{DOMAIN}/{slug}.html#services",
        "name": f"Practice areas for {c['name']}, MO",
        "itemListElement": available
    }


# ---------- city page transform ----------
def transform_city_page(slug: str, c: dict, desc_idx: int) -> tuple[str, dict]:
    """Read the city page, rewrite title/meta/JSON-LD/body sections, return new content."""
    path = ROOT / f"{slug}-mo-attorney.html"
    raw = path.read_text(encoding="utf-8")

    # 1. Title
    style = c["title_style"]
    new_title_inner = TITLE_STYLES[style](c)
    raw = TITLE_RE.sub(f"<title>{new_title_inner}</title>", raw, count=1)

    # 2. Meta description / OG / Twitter
    desc = pick_description(slug, c, desc_idx)
    if META_DESC_RE.search(raw):
        raw = META_DESC_RE.sub(f'<meta name="description" content="{desc}">', raw, count=1)
    # OG title + desc + tw title + desc — match new title (strip HTML entities for safe attribute)
    og_title = new_title_inner
    og_desc = desc
    raw = OG_TITLE_RE.sub(f'<meta property="og:title" content="{og_title}">', raw, count=1)
    raw = OG_DESC_RE.sub(f'<meta property="og:description" content="{og_desc}">', raw, count=1)
    raw = TW_TITLE_RE.sub(f'<meta name="twitter:title" content="{og_title}">', raw, count=1)
    raw = TW_DESC_RE.sub(f'<meta name="twitter:description" content="{og_desc}">', raw, count=1)

    # 3. JSON-LD: enrich the firm node + add FAQPage + add OfferCatalog (services)
    faqs = faq_for(slug, c)
    page_filename = f"{slug}-mo-attorney.html"
    faq_node = build_faq_jsonld(slug, faqs, page_filename)
    services_node = build_service_jsonld(slug, c)

    def enrich_jsonld(match):
        body = match.group(1)
        try:
            data = json.loads(body)
        except Exception:
            return match.group(0)
        if not isinstance(data, dict) or "@graph" not in data:
            return match.group(0)
        graph = data["@graph"]
        # Enrich firm node (LegalService / LocalBusiness)
        for node in graph:
            if isinstance(node, dict):
                t = node.get("@type")
                types = t if isinstance(t, list) else [t]
                if any(tt in ("LegalService","LocalBusiness","Attorney") for tt in types if isinstance(tt, str)):
                    node.setdefault("priceRange", "$$")
                    node.setdefault("paymentAccepted", ["Cash", "Check", "Credit Card"])
                    # areaServed expansion: city + county
                    node["areaServed"] = [
                        {"@type": "City", "name": f"{c['name']}, Missouri"},
                        {"@type": "AdministrativeArea", "name": f"{c['county']}, Missouri"},
                    ]
                    node.setdefault("serviceArea", {
                        "@type": "GeoCircle",
                        "geoMidpoint": {"@type": "GeoCoordinates", "latitude": 38.7894, "longitude": -90.3226},
                        "geoRadius": "80000"
                    })
                    # Add availableService as a flat array of Service references
                    node["availableService"] = [
                        {
                            "@type": "Service",
                            "name": f"{text_escape_json(label).replace('&', 'and')} in {c['name']}, MO",
                            "url": f"{DOMAIN}/{url}"
                        } for (label, url) in services_for(c)
                    ]
        # Add FAQ node
        # Strip any pre-existing FAQ node first (idempotent)
        graph = [n for n in graph if not (isinstance(n, dict) and n.get("@type") == "FAQPage")]
        graph.append(faq_node)
        data["@graph"] = graph
        return "<script type=\"application/ld+json\">\n" + json.dumps(data, indent=2, ensure_ascii=False) + "\n</script>"

    raw = SCRIPT_LD_RE.sub(enrich_jsonld, raw, count=1)

    # 4. Insert visible FAQ section + Nearby Cities section before <section class="cta-section">
    faq_section = build_visible_faq_section(c, faqs)
    nearby_section = build_nearby_section(c)
    insert_block = "\n" + faq_section + "\n" + nearby_section + "\n"

    cta_match = re.search(r'<section class="cta-section"', raw)
    if cta_match:
        # Idempotency: strip any prior city-faq-block first
        raw = strip_existing_seo_blocks(raw)
        cta_match = re.search(r'<section class="cta-section"', raw)
        raw = raw[:cta_match.start()] + insert_block + raw[cta_match.start():]
    else:
        # No CTA section — insert before </main>
        raw = strip_existing_seo_blocks(raw)
        raw = raw.replace("</main>", insert_block + "</main>", 1)

    return raw, {"faqs": faqs, "title": new_title_inner, "desc": desc}


SEO_FAQ_RE = re.compile(
    r'\n?<section class="section section-faq seo-faq">.*?</section>\s*',
    re.DOTALL
)
SEO_NEARBY_RE = re.compile(
    r'\n?<section class="section bone nearby-cities-section">.*?</section>\s*',
    re.DOTALL
)

def strip_existing_seo_blocks(html: str) -> str:
    """Remove any prior FAQ + nearby-cities blocks we inserted."""
    html = SEO_FAQ_RE.sub("\n", html)
    html = SEO_NEARBY_RE.sub("\n", html)
    return html


def build_visible_faq_section(c: dict, faqs: list[dict]) -> str:
    name = c["name"]
    items = []
    for q in faqs:
        items.append(
            f'      <div class="faq-q-block"><h3 class="faq-q-h">{q["q"]}</h3>'
            f'<p class="faq-a-p">{q["a"]}</p></div>'
        )
    items_html = "\n".join(items)
    return (
        f'<section class="section section-faq seo-faq">\n'
        f'  <div class="container">\n'
        f'    <div class="section-head reveal">\n'
        f'      <div><span class="eyebrow">Common Questions from {name}</span>'
        f'<h2>{name} legal FAQ &mdash;<br><em class="serif-em">straight answers.</em></h2></div>\n'
        f'      <div><p class="lead">The questions {name} residents and businesses ask most often. '
        f'General information; specific facts always change the analysis.</p></div>\n'
        f'    </div>\n'
        f'    <div class="seo-faq-list reveal mt-l">\n'
        f'{items_html}\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</section>'
    )


def build_nearby_section(c: dict) -> str:
    name = c["name"]
    links = []
    for slug in c.get("neighbors", [])[:5]:
        if slug in CITIES:
            label = CITIES[slug]["name"]
            links.append(f'<a href="{slug}-mo-attorney.html">{label}</a>')
        elif slug in HUBS:
            label = HUBS[slug]["name"]
            href = f"{slug}.html"
            links.append(f'<a href="{href}">{label}</a>')
        # else: silently skip — neighbor city page does not exist on our site
    if not links:
        return ""
    links_html = ' &middot; '.join(links)
    county_link = ""
    if c["county"] == "St. Louis County":
        county_link = '<a href="st-louis-county-lawyer.html">St. Louis County</a>'
    elif c["county"] == "St. Charles County":
        county_link = '<a href="st-charles-county-attorney.html">St. Charles County</a>'
    elif c["county"] == "Jefferson County":
        county_link = '<a href="jefferson-county-attorney.html">Jefferson County</a>'
    elif c["county"] == "the City of St. Louis":
        county_link = '<a href="st-louis-city-attorney.html">St. Louis City</a>'
    county_html = f'      <p class="nearby-cities-county">See also: {county_link} &middot; <a href="locations.html">All locations</a></p>\n' if county_link else ""
    return (
        f'<section class="section bone nearby-cities-section">\n'
        f'  <div class="container">\n'
        f'    <div class="section-head reveal">\n'
        f'      <div><span class="eyebrow">Neighboring Communities</span>'
        f'<h2>Nearby cities we also serve.</h2></div>\n'
        f'    </div>\n'
        f'    <div class="nearby-cities-list reveal mt-l">\n'
        f'      <p class="nearby-cities-links">{links_html}</p>\n'
        f'{county_html}'
        f'    </div>\n'
        f'  </div>\n'
        f'</section>'
    )


# ---------- hub page transform (county hubs + locations.html) ----------
def transform_hub_page(slug: str, c: dict, desc_idx: int) -> tuple[str, dict]:
    path = ROOT / f"{slug}.html"
    raw = path.read_text(encoding="utf-8")

    new_title_inner = HUB_TITLES[slug] + " | David Naumann"
    raw = TITLE_RE.sub(f"<title>{new_title_inner}</title>", raw, count=1)

    desc = pick_description(slug, c, desc_idx)
    if META_DESC_RE.search(raw):
        raw = META_DESC_RE.sub(f'<meta name="description" content="{desc}">', raw, count=1)
    raw = OG_TITLE_RE.sub(f'<meta property="og:title" content="{new_title_inner}">', raw, count=1)
    raw = OG_DESC_RE.sub(f'<meta property="og:description" content="{desc}">', raw, count=1)
    raw = TW_TITLE_RE.sub(f'<meta name="twitter:title" content="{new_title_inner}">', raw, count=1)
    raw = TW_DESC_RE.sub(f'<meta name="twitter:description" content="{desc}">', raw, count=1)

    # FAQ generation
    faqs = faq_for(slug, c)
    faq_node = build_faq_jsonld(slug, faqs)

    def enrich(match):
        body = match.group(1)
        try:
            data = json.loads(body)
        except Exception:
            return match.group(0)
        if not isinstance(data, dict) or "@graph" not in data:
            return match.group(0)
        graph = data["@graph"]
        for node in graph:
            if isinstance(node, dict):
                t = node.get("@type")
                types = t if isinstance(t, list) else [t]
                if any(tt in ("LegalService","LocalBusiness","Attorney") for tt in types if isinstance(tt, str)):
                    node.setdefault("priceRange", "$$")
                    node.setdefault("paymentAccepted", ["Cash", "Check", "Credit Card"])
                    node["areaServed"] = [
                        {"@type": "AdministrativeArea", "name": f"{c['county']}, Missouri"},
                    ]
                    node.setdefault("serviceArea", {
                        "@type": "GeoCircle",
                        "geoMidpoint": {"@type": "GeoCoordinates", "latitude": 38.7894, "longitude": -90.3226},
                        "geoRadius": "80000"
                    })
                    node["availableService"] = [
                        {
                            "@type": "Service",
                            "name": f"{text_escape_json(label).replace('&', 'and')} in {c['county']}, MO",
                            "url": f"{DOMAIN}/{url}"
                        } for (label, url) in services_for(c)
                    ]
        graph = [n for n in graph if not (isinstance(n, dict) and n.get("@type") == "FAQPage")]
        graph.append(faq_node)
        data["@graph"] = graph
        return "<script type=\"application/ld+json\">\n" + json.dumps(data, indent=2, ensure_ascii=False) + "\n</script>"

    raw = SCRIPT_LD_RE.sub(enrich, raw, count=1)

    # Insert visible FAQ + nearby blocks
    faq_section = build_visible_faq_section(c, faqs)
    nearby_section = build_hub_nearby_section(c)
    insert_block = "\n" + faq_section + "\n" + nearby_section + "\n"
    raw = strip_existing_seo_blocks(raw)
    cta_match = re.search(r'<section class="cta-section"', raw)
    if cta_match:
        raw = raw[:cta_match.start()] + insert_block + raw[cta_match.start():]
    else:
        raw = raw.replace("</main>", insert_block + "</main>", 1)

    return raw, {"faqs": faqs, "title": new_title_inner, "desc": desc}


def build_hub_nearby_section(c: dict) -> str:
    links = []
    for slug in c.get("neighbors", [])[:5]:
        if slug in CITIES:
            label = CITIES[slug]["name"]
            links.append(f'<a href="{slug}-mo-attorney.html">{label}</a>')
    if not links:
        return ""
    links_html = ' &middot; '.join(links)
    return (
        f'<section class="section bone nearby-cities-section">\n'
        f'  <div class="container">\n'
        f'    <div class="section-head reveal">\n'
        f'      <div><span class="eyebrow">Cities Within {c["name"]}</span>'
        f'<h2>Communities we represent.</h2></div>\n'
        f'    </div>\n'
        f'    <div class="nearby-cities-list reveal mt-l">\n'
        f'      <p class="nearby-cities-links">{links_html}</p>\n'
        f'      <p class="nearby-cities-county">See also: <a href="locations.html">All locations</a></p>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</section>'
    )


# ---------- locations.html transform ----------
def transform_locations() -> tuple[str, dict]:
    """Just refresh title + meta + add FAQ to locations.html. No nearby block needed."""
    path = ROOT / "locations.html"
    raw = path.read_text(encoding="utf-8")

    new_title = "All Missouri Locations Served — Florissant Attorney | David Naumann"
    raw = TITLE_RE.sub(f"<title>{new_title}</title>", raw, count=1)
    desc = "Florissant attorney serving 55+ Missouri cities across St. Louis County, St. Charles County, Jefferson County, and the City of St. Louis. Personal injury, criminal defense, DWI, workers&rsquo; comp, estate planning. (314) 831-9350."
    if META_DESC_RE.search(raw):
        raw = META_DESC_RE.sub(f'<meta name="description" content="{desc}">', raw, count=1)
    raw = OG_TITLE_RE.sub(f'<meta property="og:title" content="{new_title}">', raw, count=1)
    raw = OG_DESC_RE.sub(f'<meta property="og:description" content="{desc}">', raw, count=1)
    raw = TW_TITLE_RE.sub(f'<meta name="twitter:title" content="{new_title}">', raw, count=1)
    raw = TW_DESC_RE.sub(f'<meta name="twitter:description" content="{desc}">', raw, count=1)

    # Hub FAQ
    faqs = [
        {"q": "What counties does David Naumann & Associates serve?",
         "a": "Our primary service area is the greater St. Louis metro: St. Louis County, the City of St. Louis, St. Charles County, and Jefferson County. We work out of a Florissant office and appear in courthouses across all four jurisdictions. David Naumann is licensed in Missouri."},
        {"q": "How do I know if there's a city page for my town?",
         "a": "Browse the city list on this page — we maintain 50+ dedicated city pages plus four county hub pages. If your town isn't listed individually, the county page covers it. When in doubt, call (314) 831-9350 and we'll route you correctly."},
        {"q": "Does it matter which city I live in when choosing a lawyer?",
         "a": "It matters mostly for the municipal-court work — a local attorney who appears in that specific city's court regularly has docket familiarity. For Circuit Court matters (felony, civil litigation, probate), the courthouse is the same regardless of which Missouri city in the county you live in."},
        {"q": "Do you handle cases outside the St. Louis metro?",
         "a": "We focus on the four-county St. Louis metro. We do not practice outside Missouri. For matters in central or western Missouri, we can usually refer you to qualified local counsel."},
        {"q": "What's the fastest way to get a consultation?",
         "a": "Call (314) 831-9350. Most calls are returned the same business day. The initial consultation is free, by phone or in person at our Florissant office."},
    ]
    faq_node = build_faq_jsonld("locations", faqs)

    def enrich(match):
        body = match.group(1)
        try:
            data = json.loads(body)
        except Exception:
            return match.group(0)
        if not isinstance(data, dict) or "@graph" not in data:
            return match.group(0)
        graph = data["@graph"]
        graph = [n for n in graph if not (isinstance(n, dict) and n.get("@type") == "FAQPage")]
        graph.append(faq_node)
        data["@graph"] = graph
        return "<script type=\"application/ld+json\">\n" + json.dumps(data, indent=2, ensure_ascii=False) + "\n</script>"

    raw = SCRIPT_LD_RE.sub(enrich, raw, count=1)

    # Insert visible FAQ before CTA
    locations_data = {"name": "St. Louis Metro"}
    faq_section = build_visible_faq_section(locations_data, faqs)
    raw = strip_existing_seo_blocks(raw)
    cta_match = re.search(r'<section class="cta-section"', raw)
    if cta_match:
        raw = raw[:cta_match.start()] + "\n" + faq_section + "\n" + raw[cta_match.start():]
    else:
        raw = raw.replace("</main>", "\n" + faq_section + "\n</main>", 1)

    return raw, {"faqs": faqs, "title": new_title, "desc": desc}


# ---------- sitemap ----------
def update_sitemap():
    path = ROOT / "sitemap.xml"
    raw = path.read_text(encoding="utf-8")
    pages = (
        [f"{slug}-mo-attorney.html" for slug in CITIES.keys()]
        + [f"{slug}.html" for slug in HUBS.keys()]
        + ["locations.html"]
    )
    for fname in pages:
        # bump lastmod for this URL
        pat = re.compile(rf'(<url><loc>{re.escape(DOMAIN)}/{re.escape(fname)}</loc>)<lastmod>[^<]+</lastmod>')
        if pat.search(raw):
            raw = pat.sub(r'\1<lastmod>' + TODAY + '</lastmod>', raw)
        else:
            # Look without lastmod
            pat2 = re.compile(rf'(<url><loc>{re.escape(DOMAIN)}/{re.escape(fname)}</loc>)([^<]*)')
            raw = pat2.sub(r'\1<lastmod>' + TODAY + r'</lastmod>\2', raw)
    safe_write(path, raw, kind="text")


# ---------- CSS ----------
SEO_CSS = """
/* ============ SEO FAQ + Nearby Cities ============ */
.section-faq.seo-faq{padding:clamp(56px,7vw,96px) 0}
.seo-faq-list{display:flex;flex-direction:column;gap:0;border-top:1px solid var(--rule);margin-top:32px}
.faq-q-block{padding:28px 0;border-bottom:1px solid var(--rule)}
.faq-q-h{font-family:var(--display);font-size:clamp(17px,1.6vw,21px);font-weight:600;letter-spacing:-0.005em;line-height:1.25;color:var(--ink);margin:0 0 12px}
.faq-a-p{font-size:15.5px;line-height:1.65;color:var(--ink-2);max-width:72ch;margin:0}
.nearby-cities-section{padding:clamp(40px,5vw,72px) 0}
.nearby-cities-list{margin-top:24px}
.nearby-cities-links{font-family:var(--display);font-size:clamp(16px,1.5vw,18px);line-height:1.7;color:var(--ink);margin:0 0 12px}
.nearby-cities-links a{color:var(--brass-d);text-decoration:none;border-bottom:1px solid transparent;transition:border-color 0.2s}
.nearby-cities-links a:hover{border-bottom-color:var(--brass-d)}
.nearby-cities-county{font-size:13.5px;color:var(--muted);font-family:var(--mono);letter-spacing:0.06em;margin:0}
.nearby-cities-county a{color:var(--brass-d);text-decoration:none}
.nearby-cities-county a:hover{text-decoration:underline}
@media (max-width:640px){.faq-q-h{font-size:17px}.faq-a-p{font-size:15px}.nearby-cities-links{font-size:16px;line-height:1.8}}
"""

def append_css_if_missing():
    """Append the SEO CSS to src/css/49-misc-utils.css if not already present, then rebuild."""
    src = ROOT / "src/css/49-misc-utils.css"
    raw = src.read_text(encoding="utf-8")
    if ".section-faq.seo-faq" in raw:
        return False
    new = raw.rstrip() + "\n\n" + SEO_CSS.strip() + "\n"
    safe_write(src, new, kind="css")
    return True


def main():
    print("[seo_optimize_cities] starting...")
    # Ensure CSS is added
    css_added = append_css_if_missing()
    if css_added:
        print("  - appended SEO CSS to src/css/49-misc-utils.css")
        # rebuild
        import subprocess
        r = subprocess.run([sys.executable, "tools/build-css.py"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            print("  - build-css.py FAILED:")
            print(r.stderr)
            return 1
        print("  - rebuilt assets/css/styles.css")

    # Process cities
    samples = []
    written = 0
    for i, (slug, c) in enumerate(sorted(CITIES.items())):
        new_html, meta = transform_city_page(slug, c, i)
        path = ROOT / f"{slug}-mo-attorney.html"
        try:
            safe_write(path, new_html, kind="html")
        except Exception as e:
            print(f"  [FAIL] {slug}: {e}")
            return 1
        written += 1
        if i in (0, 12, 25, 38, 52):
            samples.append((slug, meta))

    # Process hubs
    for i, (slug, c) in enumerate(sorted(HUBS.items())):
        new_html, meta = transform_hub_page(slug, c, i + 53)
        path = ROOT / f"{slug}.html"
        try:
            safe_write(path, new_html, kind="html")
        except Exception as e:
            print(f"  [FAIL hub] {slug}: {e}")
            return 1
        written += 1

    # locations.html
    new_html, meta = transform_locations()
    path = ROOT / "locations.html"
    try:
        safe_write(path, new_html, kind="html")
    except Exception as e:
        print(f"  [FAIL locations] {e}")
        return 1
    written += 1

    # Sitemap
    update_sitemap()

    print(f"[seo_optimize_cities] DONE. Pages rewritten: {written}")
    print(f"  - cities: {len(CITIES)}  hubs: {len(HUBS)}  + locations.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
