from sqlalchemy import Column, ForeignKey, UniqueConstraint, PrimaryKeyConstraint
import sqlalchemy as sa
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.postgresql import UUID, JSONB, CITEXT
Base = declarative_base()


class Brands(Base):
    __tablename__ = 'brands'

    id = Column(sa.BigInteger, nullable=False)
    slug = Column(sa.Text, nullable=False)
    name = Column(sa.Text, nullable=False)
    country_code = Column(sa.String(2))
    site_url = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class Categories(Base):
    __tablename__ = 'categories'

    id = Column(sa.BigInteger, nullable=False)
    slug = Column(sa.Text, nullable=False)
    name = Column(sa.Text, nullable=False)
    parent_id = Column(sa.BigInteger)
    emoji = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class CustomerAddresses(Base):
    __tablename__ = 'customer_addresses'

    id = Column(sa.BigInteger, nullable=False)
    customer_id = Column(sa.BigInteger, nullable=False)
    kind = Column(sa.Text, nullable=False, server_default=sa.text('"shipping\'::public.address_type"'))
    country_code = Column(sa.String(2), nullable=False, server_default=sa.text('"GE\'::bpchar"'))
    region = Column(sa.Text)
    city = Column(sa.Text, nullable=False)
    district = Column(sa.Text)
    street = Column(sa.Text, nullable=False)
    building = Column(sa.Text)
    apartment = Column(sa.Text)
    postal_code = Column(sa.Text)
    contact_name = Column(sa.Text)
    contact_phone = Column(sa.Text)
    is_default = Column(sa.Boolean, nullable=False, server_default=sa.text('false'))
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class Customers(Base):
    __tablename__ = 'customers'

    id = Column(sa.BigInteger, nullable=False)
    user_ref = Column(sa.Text)
    name = Column(sa.Text, nullable=False)
    email = Column(sa.Text)
    phone = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    user_id = Column(sa.BigInteger)


class InventoryMovements(Base):
    __tablename__ = 'inventory_movements'

    id = Column(sa.BigInteger, nullable=False)
    product_id = Column(sa.BigInteger, nullable=False)
    warehouse_id = Column(sa.BigInteger)
    move_type = Column(sa.Text, nullable=False)
    qty = Column(sa.Integer, nullable=False)
    reason = Column(sa.Text)
    order_id = Column(sa.BigInteger)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class OrderItems(Base):
    __tablename__ = 'order_items'

    id = Column(sa.BigInteger, nullable=False)
    order_id = Column(sa.BigInteger, nullable=False)
    product_id = Column(sa.BigInteger, nullable=False)
    qty = Column(sa.Integer, nullable=False)
    unit_price = Column(sa.Text, nullable=False)
    total = Column(sa.Text, nullable=False)


class Orders(Base):
    __tablename__ = 'orders'

    id = Column(sa.BigInteger, nullable=False)
    customer_id = Column(sa.BigInteger)
    status = Column(sa.Text, nullable=False, server_default=sa.text('"pending\'::public.order_status"'))
    subtotal = Column(sa.Text, nullable=False, server_default=sa.text('0'))
    shipping_fee = Column(sa.Text, nullable=False, server_default=sa.text('0'))
    discount = Column(sa.Text, nullable=False, server_default=sa.text('0'))
    total = Column(sa.Text, nullable=False, server_default=sa.text('0'))
    currency = Column(sa.String(3), nullable=False, server_default=sa.text('"EUR\'::bpchar"'))
    billing_address_id = Column(sa.BigInteger)
    shipping_address_id = Column(sa.BigInteger)
    note = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class PaymentProviders(Base):
    __tablename__ = 'payment_providers'

    id = Column(sa.SmallInteger, nullable=False)
    code = Column(sa.Text, nullable=False)
    name = Column(sa.Text, nullable=False)


class PaymentRefunds(Base):
    __tablename__ = 'payment_refunds'

    id = Column(sa.BigInteger, nullable=False)
    payment_id = Column(sa.BigInteger, nullable=False)
    amount = Column(sa.Text, nullable=False)
    currency = Column(sa.String(3), nullable=False, server_default=sa.text('"EUR\'::bpchar"'))
    provider_refund_id = Column(sa.Text)
    reason = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class PaymentTransactions(Base):
    __tablename__ = 'payment_transactions'

    id = Column(sa.BigInteger, nullable=False)
    payment_id = Column(sa.BigInteger, nullable=False)
    kind = Column(sa.Text, nullable=False)
    amount = Column(sa.Text, nullable=False)
    currency = Column(sa.String(3), nullable=False, server_default=sa.text('"EUR\'::bpchar"'))
    provider_transaction_id = Column(sa.Text)
    result = Column(sa.Text, nullable=False)
    raw_payload = Column(JSONB)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class PaymentWebhooks(Base):
    __tablename__ = 'payment_webhooks'

    id = Column(sa.BigInteger, nullable=False)
    provider_id = Column(sa.SmallInteger, nullable=False)
    event_type = Column(sa.Text)
    signature = Column(sa.Text)
    payload = Column(JSONB)
    processed = Column(sa.Boolean, nullable=False, server_default=sa.text('false'))
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    processed_at = Column(sa.TIMESTAMP(timezone=True))


class Payments(Base):
    __tablename__ = 'payments'

    id = Column(sa.BigInteger, nullable=False)
    order_id = Column(sa.BigInteger, nullable=False)
    provider_id = Column(sa.SmallInteger, nullable=False)
    amount = Column(sa.Text, nullable=False)
    currency = Column(sa.String(3), nullable=False, server_default=sa.text('"EUR\'::bpchar"'))
    status = Column(sa.Text, nullable=False, server_default=sa.text('"initiated\'::public.payment_status"'))
    provider_payment_id = Column(sa.Text)
    description = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class ProductAttributes(Base):
    __tablename__ = 'product_attributes'

    id = Column(sa.BigInteger, nullable=False)
    product_id = Column(sa.BigInteger, nullable=False)
    name = Column(sa.Text, nullable=False)
    value = Column(sa.Text, nullable=False)


class ProductImages(Base):
    __tablename__ = 'product_images'

    id = Column(sa.BigInteger, nullable=False)
    product_id = Column(sa.BigInteger, nullable=False)
    url = Column(sa.Text)
    local_path = Column(sa.Text)
    is_primary = Column(sa.Boolean, nullable=False, server_default=sa.text('false'))
    sort_order = Column(sa.SmallInteger, nullable=False, server_default=sa.text('0'))
    width_px = Column(sa.Integer)
    height_px = Column(sa.Integer)
    sha256 = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class ProductPrices(Base):
    __tablename__ = 'product_prices'

    id = Column(sa.BigInteger, nullable=False)
    product_id = Column(sa.BigInteger, nullable=False)
    kind = Column(sa.Text, nullable=False)
    amount = Column(sa.Text, nullable=False)
    currency = Column(sa.String(3), nullable=False, server_default=sa.text('"EUR\'::bpchar"'))
    valid_from = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    valid_to = Column(sa.TIMESTAMP(timezone=True))


class Products(Base):
    __tablename__ = 'products'

    id = Column(sa.BigInteger, nullable=False)
    sku = Column(sa.Text, nullable=False)
    slug = Column(sa.Text, nullable=False)
    title = Column(sa.Text, nullable=False)
    brand_id = Column(sa.BigInteger)
    category_id = Column(sa.BigInteger)
    de_price_eur = Column(sa.Text)
    ge_target_price_eur = Column(sa.Text)
    target_margin_pct = Column(sa.Text)
    currency = Column(sa.String(3), nullable=False, server_default=sa.text('"EUR\'::bpchar"'))
    short_description = Column(sa.Text)
    long_description = Column(sa.Text)
    source_url = Column(sa.Text)
    is_active = Column(sa.Boolean, nullable=False, server_default=sa.text('true'))
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class Sales(Base):
    __tablename__ = 'sales'

    id = Column(sa.BigInteger, nullable=False)
    order_id = Column(sa.BigInteger)
    product_id = Column(sa.BigInteger)
    qty = Column(sa.Integer, nullable=False)
    revenue = Column(sa.Text, nullable=False)
    margin = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class StockItems(Base):
    __tablename__ = 'stock_items'

    id = Column(sa.BigInteger, nullable=False)
    warehouse_id = Column(sa.BigInteger, nullable=False)
    product_id = Column(sa.BigInteger, nullable=False)
    quantity = Column(sa.Integer, nullable=False, server_default=sa.text('0'))
    reserved = Column(sa.Integer, nullable=False, server_default=sa.text('0'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))


class Users(Base):
    __tablename__ = 'users'

    id = Column(sa.Integer, nullable=False)
    email = Column(sa.String(255), nullable=False)
    password_hash = Column(sa.String(255), nullable=False)
    is_admin = Column(sa.Boolean, nullable=False)


class Warehouses(Base):
    __tablename__ = 'warehouses'

    id = Column(sa.BigInteger, nullable=False)
    name = Column(sa.Text, nullable=False)
    location = Column(sa.Text)
    created_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
    updated_at = Column(sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()'))
