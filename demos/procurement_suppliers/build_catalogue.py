"""Create a synthetic supplier-ID variant without modifying the original catalogue."""
import csv
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
source = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'original_catalogue.csv'
with source.open(newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = [x for x in reader.fieldnames if x != 'stock_units']
for row in rows:
    if row['supplier'] == 'BMS-01':
        row['supplier'] = 'SUP-01'
    elif row['supplier'] == 'HTP-02':
        row['supplier'] = 'SUP-03' if row['sku'] in {'HT-201', 'HT-202', 'HT-203'} else 'SUP-05'
    else:
        raise ValueError(f"Unexpected original supplier: {row['supplier']}")
    row.pop('stock_units', None)
with (root / 'documents/catalogue.csv').open('w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
