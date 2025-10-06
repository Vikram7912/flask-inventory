from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Product(db.Model):
    __tablename__ = "products"
    product_id = db.Column(db.String, primary_key=True)  # using string primary key allowed
    name = db.Column(db.String, nullable=False)
    description = db.Column(db.String, nullable=True)

    def __repr__(self):
        return f"<Product {self.product_id} {self.name}>"

class Location(db.Model):
    __tablename__ = "locations"
    location_id = db.Column(db.String, primary_key=True)  # string primary key allowed
    name = db.Column(db.String, nullable=False)
    description = db.Column(db.String, nullable=True)

    def __repr__(self):
        return f"<Location {self.location_id} {self.name}>"

class ProductMovement(db.Model):
    __tablename__ = "product_movements"
    movement_id = db.Column(db.String, primary_key=True)  # use string id so it matches test note
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    from_location = db.Column(db.String, db.ForeignKey("locations.location_id"), nullable=True)
    to_location = db.Column(db.String, db.ForeignKey("locations.location_id"), nullable=True)
    product_id = db.Column(db.String, db.ForeignKey("products.product_id"), nullable=False)
    qty = db.Column(db.Integer, nullable=False)

    def __repr__(self):
        return f"<Movement {self.movement_id} prod={self.product_id} qty={self.qty} from={self.from_location} to={self.to_location}>"
