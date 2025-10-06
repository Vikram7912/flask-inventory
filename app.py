import os
import uuid
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Product, Location, ProductMovement
from sqlalchemy import text  # add this import at the top of your file




BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "inventory.db")

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'dev-secret-key'  # change in prod
    db.init_app(app)
    return app

app = create_app()

@app.before_request
def init_db_once():
    if not hasattr(app, '_db_initialized'):
        if not os.path.exists(DB_PATH):
            with app.app_context():
                db.create_all()
                seed_data()
        app._db_initialized = True


def seed_data():
    # create sample products
    p1 = Product(product_id="P-A", name="Product A", description="High-quality widget A")
    p2 = Product(product_id="P-B", name="Product B", description="High-quality widget B")
    p3 = Product(product_id="P-C", name="Product C", description="High-quality widget C")
    p4 = Product(product_id="P-D", name="Product D", description="Seasonal product D")

    # create sample locations
    l1 = Location(location_id="L-X", name="Warehouse X", description="Primary warehouse")
    l2 = Location(location_id="L-Y", name="Warehouse Y", description="Secondary warehouse")
    l3 = Location(location_id="L-Z", name="Store Z", description="Retail outlet")
    l4 = Location(location_id="L-W", name="Overflow W", description="Overflow storage")

    db.session.add_all([p1, p2, p3, p4, l1, l2, l3, l4])
    db.session.commit()

    # create ~20 movements, some inbound (from None), some outbound (to None), some transfers
    movements = []
    now = datetime.utcnow()
    # inbound: move into locations
    movements.append(ProductMovement(
        movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=20),
        from_location=None, to_location="L-X", product_id="P-A", qty=50
    ))
    movements.append(ProductMovement(
        movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=19),
        from_location=None, to_location="L-X", product_id="P-B", qty=30
    ))
    movements.append(ProductMovement(
        movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=18),
        from_location=None, to_location="L-Y", product_id="P-A", qty=40
    ))
    movements.append(ProductMovement(
        movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=17),
        from_location=None, to_location="L-Z", product_id="P-C", qty=20
    ))

    # transfers
    movements.append(ProductMovement(
        movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=16),
        from_location="L-X", to_location="L-Y", product_id="P-A", qty=10
    ))
    movements.append(ProductMovement(
        movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=15),
        from_location="L-X", to_location="L-Z", product_id="P-B", qty=5
    ))

    # outbound
    movements.append(ProductMovement(
        movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=14),
        from_location="L-Y", to_location=None, product_id="P-A", qty=3
    ))

    # more random movements to reach ~20
    import random
    products = ["P-A", "P-B", "P-C", "P-D"]
    locations = [None, "L-X", "L-Y", "L-Z", "L-W"]
    for i in range(13):
        # create moves with different combos, ensuring at least one from/to is present
        prod = random.choice(products)
        # either inbound (from None), outbound (to None), or transfer
        t = random.random()
        if t < 0.35:
            # inbound
            from_loc = None
            to_loc = random.choice(["L-X","L-Y","L-Z","L-W"])
            qty = random.randint(1, 40)
        elif t < 0.7:
            # outbound
            from_loc = random.choice(["L-X","L-Y","L-Z","L-W"])
            to_loc = None
            qty = random.randint(1, 20)
        else:
            # transfer
            from_loc = random.choice(["L-X","L-Y","L-Z","L-W"])
            to_candidates = [l for l in ["L-X","L-Y","L-Z","L-W"] if l != from_loc]
            to_loc = random.choice(to_candidates)
            qty = random.randint(1, 15)

        movements.append(ProductMovement(
            movement_id=str(uuid.uuid4()), timestamp=now - timedelta(days=random.randint(1,13)),
            from_location=from_loc, to_location=to_loc, product_id=prod, qty=qty
        ))

    db.session.add_all(movements)
    db.session.commit()

@app.route('/')
def index():
    return render_template('index.html')

# -----------------------
# Products routes
# -----------------------
@app.route('/products')
def products_list():
    products = Product.query.order_by(Product.name).all()
    return render_template('products_list.html', products=products)

@app.route('/products/add', methods=['GET', 'POST'])
def product_add():
    if request.method == 'POST':
        pid = request.form['product_id'].strip()
        name = request.form['name'].strip()
        desc = request.form.get('description','').strip()
        if not pid or not name:
            flash("Product ID and name are required.", "danger")
            return redirect(url_for('product_add'))
        if Product.query.get(pid):
            flash("Product ID already exists. Choose another ID.", "danger")
            return redirect(url_for('product_add'))
        p = Product(product_id=pid, name=name, description=desc)
        db.session.add(p)
        db.session.commit()
        flash("Product added.", "success")
        return redirect(url_for('products_list'))
    return render_template('product_form.html', action="Add", product=None)

@app.route('/products/edit/<product_id>', methods=['GET','POST'])
def product_edit(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        product.name = request.form['name'].strip()
        product.description = request.form.get('description','').strip()
        db.session.commit()
        flash("Product updated.", "success")
        return redirect(url_for('products_list'))
    return render_template('product_form.html', action="Edit", product=product)

@app.route('/products/view/<product_id>')
def product_view(product_id):
    product = Product.query.get_or_404(product_id)
    movements = ProductMovement.query.filter_by(product_id=product_id).order_by(ProductMovement.timestamp.desc()).all()
    return render_template('product_view.html', product=product, movements=movements)

# -----------------------
# Locations routes
# -----------------------
@app.route('/locations')
def locations_list():
    locations = Location.query.order_by(Location.name).all()
    return render_template('locations_list.html', locations=locations)

@app.route('/locations/add', methods=['GET','POST'])
def location_add():
    if request.method == 'POST':
        lid = request.form['location_id'].strip()
        name = request.form['name'].strip()
        desc = request.form.get('description','').strip()
        if not lid or not name:
            flash("Location ID and name are required.", "danger")
            return redirect(url_for('location_add'))
        if Location.query.get(lid):
            flash("Location ID already exists. Choose another ID.", "danger")
            return redirect(url_for('location_add'))
        loc = Location(location_id=lid, name=name, description=desc)
        db.session.add(loc)
        db.session.commit()
        flash("Location added.", "success")
        return redirect(url_for('locations_list'))
    return render_template('location_form.html', action="Add", location=None)

@app.route('/locations/edit/<location_id>', methods=['GET','POST'])
def location_edit(location_id):
    loc = Location.query.get_or_404(location_id)
    if request.method == 'POST':
        loc.name = request.form['name'].strip()
        loc.description = request.form.get('description','').strip()
        db.session.commit()
        flash("Location updated.", "success")
        return redirect(url_for('locations_list'))
    return render_template('location_form.html', action="Edit", location=loc)

@app.route('/locations/view/<location_id>')
def location_view(location_id):
    loc = Location.query.get_or_404(location_id)
    movements = ProductMovement.query.filter(
        (ProductMovement.from_location == location_id) | (ProductMovement.to_location == location_id)
    ).order_by(ProductMovement.timestamp.desc()).all()
    return render_template('location_view.html', location=loc, movements=movements)

# -----------------------
# Movements routes
# -----------------------
@app.route('/movements')
def movements_list():
    movements = ProductMovement.query.order_by(ProductMovement.timestamp.desc()).all()
    return render_template('movements_list.html', movements=movements)

@app.route('/movements/add', methods=['GET','POST'])
def movement_add():
    products = Product.query.order_by(Product.name).all()
    locations = Location.query.order_by(Location.name).all()
    if request.method == 'POST':
        prod = request.form['product_id']
        from_loc = request.form.get('from_location') or None
        to_loc = request.form.get('to_location') or None
        qty = int(request.form['qty'])
        ts_str = request.form.get('timestamp')
        if ts_str:
            timestamp = datetime.fromisoformat(ts_str)
        else:
            timestamp = datetime.utcnow()
        if not prod or qty <= 0:
            flash("Product and positive quantity required.", "danger")
            return redirect(url_for('movement_add'))
        # ensure at least one of from_loc or to_loc filled
        if not from_loc and not to_loc:
            flash("Either From or To location must be provided.", "danger")
            return redirect(url_for('movement_add'))
        mv = ProductMovement(
            movement_id=str(uuid.uuid4()),
            timestamp=timestamp,
            from_location=from_loc,
            to_location=to_loc,
            product_id=prod,
            qty=qty
        )
        db.session.add(mv)
        db.session.commit()
        flash("Movement recorded.", "success")
        return redirect(url_for('movements_list'))
    return render_template('movement_form.html', products=products, locations=locations, movement=None, action="Add")

@app.route('/movements/edit/<movement_id>', methods=['GET','POST'])
def movement_edit(movement_id):
    mv = ProductMovement.query.get_or_404(movement_id)
    products = Product.query.order_by(Product.name).all()
    locations = Location.query.order_by(Location.name).all()
    if request.method == 'POST':
        mv.product_id = request.form['product_id']
        mv.from_location = request.form.get('from_location') or None
        mv.to_location = request.form.get('to_location') or None
        mv.qty = int(request.form['qty'])
        ts_str = request.form.get('timestamp')
        if ts_str:
            mv.timestamp = datetime.fromisoformat(ts_str)
        db.session.commit()
        flash("Movement updated.", "success")
        return redirect(url_for('movements_list'))
    return render_template('movement_form.html', products=products, locations=locations, movement=mv, action="Edit")

@app.route('/movements/view/<movement_id>')
def movement_view(movement_id):
    mv = ProductMovement.query.get_or_404(movement_id)
    return render_template('movement_form.html', products=[mv.product_id], locations=[], movement=mv, action="View")

# -----------------------
# Balance report
# -----------------------
@app.route('/report/balance')
def report_balance():
    # produce rows: product_name, location_name, qty
    # Logic:
    # For each product and each location, sum of inbound to that location for that product
    # minus sum of outbound from that location for that product
    # We'll do this using raw SQL for clarity.
    sql = """
    SELECT p.product_id, p.name as product_name, l.location_id, l.name as location_name,
        IFNULL(inb.in_qty,0) - IFNULL(outb.out_qty,0) AS balance_qty
    FROM products p
    CROSS JOIN locations l
    LEFT JOIN (
        SELECT product_id, to_location, SUM(qty) AS in_qty
        FROM product_movements
        WHERE to_location IS NOT NULL
        GROUP BY product_id, to_location
    ) inb ON inb.product_id = p.product_id AND inb.to_location = l.location_id
    LEFT JOIN (
        SELECT product_id, from_location, SUM(qty) AS out_qty
        FROM product_movements
        WHERE from_location IS NOT NULL
        GROUP BY product_id, from_location
    ) outb ON outb.product_id = p.product_id AND outb.from_location = l.location_id
    ORDER BY p.name, l.name
    """
    rows = db.session.execute(text(sql)).fetchall()

    # convert to list of dicts
    results = [dict(product_id=r[0], product_name=r[1], location_id=r[2], location_name=r[3], qty=r[4]) for r in rows]
    return render_template('report_balance.html', rows=results)

# -----------------------
# Helpers
# -----------------------
@app.template_filter('datetimefmt')
def datetimefmt(value):
    if not value:
        return ""
    return value.strftime("%Y-%m-%d %H:%M:%S")

if __name__ == "__main__":
    app.run(debug=True)
