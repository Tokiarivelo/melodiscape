"""forged_objects: the objects a user kept from the forge (spec 18 task 9.2)

Revision ID: 0010_forged_objects
Revises: 0009_world_layouts
"""

import sqlalchemy as sa
from alembic import op

revision = "0010_forged_objects"
down_revision = "0009_world_layouts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "forged_objects",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("owner_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("object_id", sa.String(40), nullable=False),
        sa.Column("family", sa.String(16), nullable=False),
        sa.Column("title", sa.String(40), nullable=False),
        sa.Column("rim", sa.String(7), nullable=False),
        sa.Column("block_material", sa.String(16), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False),
        sa.Column("song_id", sa.String(64), nullable=True),
        sa.Column("song_title", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_forged_objects_owner_id", "forged_objects", ["owner_id"])


def downgrade() -> None:
    op.drop_index("ix_forged_objects_owner_id", table_name="forged_objects")
    op.drop_table("forged_objects")
