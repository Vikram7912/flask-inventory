# Flask Inventory Management (Hiring Test)

Small Flask application that manages Products, Locations and ProductMovements using SQLite.

## Features
- Add / Edit / View Products
- Add / Edit / View Locations
- Add / Edit / View Product Movements (inbound, outbound, transfers)
- Balance report: product quantity per location (Product, Warehouse, Qty)
- Seeded sample data (3–4 products, 4 locations, ~20 movements)

## Tech stack
- Python 3.10+ (works with 3.8+)
- Flask
- Flask-SQLAlchemy
- SQLite (file `inventory.db` created automatically)

## Run locally

1. Clone repository / copy files:
   ```bash
   git clone <your-repo-url>
   cd flask-inventory
