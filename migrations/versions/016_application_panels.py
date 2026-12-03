"""Support alliance and aircraft order panels alongside membership applications."""

import sqlalchemy as sa
from alembic import op

revision = "016"
down_revision = "015"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("recruitment_settings", "recruitment_applications"):
        op.add_column(table, sa.Column("kind", sa.String(20), nullable=False, server_default="MEMBERSHIP"))
    op.add_column("recruitment_settings", sa.Column("applicant_role_id", sa.BigInteger(), nullable=True))
    op.drop_constraint("recruitment_settings_guild_id_key", "recruitment_settings", type_="unique")
    op.create_unique_constraint("uq_recruitment_guild_kind", "recruitment_settings", ["guild_id", "kind"])


def downgrade():
    connection = op.get_bind()
    for table in ("recruitment_settings", "recruitment_applications"):
        if connection.scalar(sa.text(f"SELECT EXISTS (SELECT 1 FROM {table} WHERE kind <> 'MEMBERSHIP')")):
            raise RuntimeError("Export alliance and aircraft records before downgrading application panels")
    op.drop_constraint("uq_recruitment_guild_kind", "recruitment_settings", type_="unique")
    op.create_unique_constraint("recruitment_settings_guild_id_key", "recruitment_settings", ["guild_id"])
    op.drop_column("recruitment_settings", "applicant_role_id")
    op.drop_column("recruitment_applications", "kind")
    op.drop_column("recruitment_settings", "kind")
