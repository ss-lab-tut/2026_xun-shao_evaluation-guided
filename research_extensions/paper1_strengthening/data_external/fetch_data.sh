#!/bin/sh
# Phase 4 raw data (reports/phase4_data_sources.md). Downloads into data_external/raw and checks
# SHA-256 against SHA256SUMS. Run from data_external/.
set -e
mkdir -p raw/aemo
# Ausgrid Solar home half-hour data, 1 July 2012 - 30 June 2013 (CC BY, Ausgrid). The official URL
# returned 404 on 2026-11-06; the file is taken from the Internet Archive capture of that URL.
curl -sL -o raw/ausgrid_2012_13.zip \
  "http://web.archive.org/web/20251226094859id_/https://www.ausgrid.com.au/-/media/Documents/Data-to-share/Solar-home-electricity-data/Solar-home-half-hour-data---1-July-2012-to-30-June-2013.zip"
# AEMO aggregated price and demand data, NSW1, 30-minute trading intervals (AEMO general permission
# with attribution).
for ym in 201207 201208 201209 201210 201211 201212 201301 201302 201303 201304 201305 201306; do
  curl -sL -A "Mozilla/5.0" -o raw/aemo/PRICE_AND_DEMAND_${ym}_NSW1.csv \
    "https://www.aemo.com.au/aemo/data/nem/priceanddemand/PRICE_AND_DEMAND_${ym}_NSW1.csv"
done
shasum -a 256 -c SHA256SUMS
(cd raw && unzip -o -q ausgrid_2012_13.zip)
