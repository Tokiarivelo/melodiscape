"""world_layouts: the director's layout of a (song scope, template, base plan), stored until regenerated or edited

Revision ID: 0009_world_layouts
Revises: 0008_model_assets
"""

import sqlalchemy as sa
from alembic import op

revision = "0009_world_layouts"
down_revision = "0008_model_assets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "world_layouts",
        sa.Column("scope", sa.String(80), primary_key=True),
        sa.Column("template_id", sa.String(80), primary_key=True),
        sa.Column("plan", sa.String(16), primary_key=True),
        sa.Column("inventory_digest", sa.String(64), nullable=False),
        sa.Column("layout_json", sa.Text(), nullable=False),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("model", sa.String(120), nullable=False),
        sa.Column("prompt_version", sa.String(32), nullable=False),
        sa.Column("edited", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("world_layouts")
