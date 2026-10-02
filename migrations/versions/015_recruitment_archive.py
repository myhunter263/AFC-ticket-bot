"""Persist recruitment archive destination, receipt and closing moderator."""
import sqlalchemy as sa
from alembic import op

revision = "015"
down_revision = "014"
branch_labels = depends_on = None


def upgrade():
    op.add_column("recruitment_settings", sa.Column("archive_channel_id", sa.BigInteger(), nullable=True))
    op.add_column("recruitment_applications", sa.Column("closed_by", sa.BigInteger(), nullable=True))
    op.add_column("recruitment_applications", sa.Column("archive_message_id", sa.BigInteger(), nullable=True))


def downgrade():
    op.drop_column("recruitment_applications", "archive_message_id")
    op.drop_column("recruitment_applications", "closed_by")
    op.drop_column("recruitment_settings", "archive_channel_id")
