"""Add carts, coupons, settings, audits

Revision ID: 20250920102032
Revises: e8e1be841d36
Create Date: 2025-09-20 10:20:32
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20250920102032"
down_revision = "e8e1be841d36"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # carts
    op.create_table(
        "carts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("guest_token", sa.String(64), nullable=True, unique=True),
        sa.Column("currency", sa.String(3), nullable=False, server_default=sa.text("'GEL'")),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("discount", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("shipping", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("total", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("idx_carts_user_id", "carts", ["user_id"])
    op.create_index("idx_carts_updated_at", "carts", ["updated_at"])

    # cart_items
    op.create_table(
        "cart_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("cart_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("total_price", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cart_id"], ["carts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("cart_id", "product_id", name="uq_cart_item_unique_product"),
    )
    op.create_index("idx_cart_items_cart_id", "cart_items", ["cart_id"])
    op.create_index("idx_cart_items_product_id", "cart_items", ["product_id"])

    # coupons
    op.create_table(
        "coupons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(64), nullable=False, unique=True),
        sa.Column("discount_type", sa.String(10), nullable=False, server_default=sa.text("'amount'")),  # 'percent' or 'amount'
        sa.Column("value", sa.Numeric(12, 2), nullable=False),
        sa.Column("min_total", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("usage_limit", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("valid_from", sa.DateTime(), nullable=True),
        sa.Column("valid_to", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_coupons_code", "coupons", ["code"])

    # coupon_redemptions
    op.create_table(
        "coupon_redemptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("coupon_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("order_id", sa.Integer(), nullable=True),
        sa.Column("cart_id", sa.Integer(), nullable=True),
        sa.Column("redeemed_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["coupon_id"], ["coupons.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["cart_id"], ["carts.id"], ondelete="SET NULL"),
    )
    op.create_index("idx_coupon_redemptions_coupon_id", "coupon_redemptions", ["coupon_id"])
    op.create_index("idx_coupon_redemptions_user_id", "coupon_redemptions", ["user_id"])

    # settings (key/value)
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key", sa.String(100), nullable=False, unique=True),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_settings_key", "settings", ["key"])

    # audits
    op.create_table(
        "audits",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("entity", sa.String(50), nullable=False),
        sa.Column("entity_id", sa.BigInteger(), nullable=True),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ip", sa.String(45), nullable=True),
        sa.Column("ua", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("idx_audits_entity", "audits", ["entity"])
    op.create_index("idx_audits_created_at", "audits", ["created_at"])


def downgrade() -> None:
    op.drop_index("idx_audits_created_at", table_name="audits")
    op.drop_index("idx_audits_entity", table_name="audits")
    op.drop_table("audits")

    op.drop_index("idx_settings_key", table_name="settings")
    op.drop_table("settings")

    op.drop_index("idx_coupon_redemptions_user_id", table_name="coupon_redemptions")
    op.drop_index("idx_coupon_redemptions_coupon_id", table_name="coupon_redemptions")
    op.drop_table("coupon_redemptions")

    op.drop_index("idx_coupons_code", table_name="coupons")
    op.drop_table("coupons")

    op.drop_index("idx_cart_items_product_id", table_name="cart_items")
    op.drop_index("idx_cart_items_cart_id", table_name="cart_items")
    op.drop_table("cart_items")

    op.drop_index("idx_carts_updated_at", table_name="carts")
    op.drop_index("idx_carts_user_id", table_name="carts")
    op.drop_table("carts")
