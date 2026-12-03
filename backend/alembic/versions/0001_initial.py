"""Migración inicial: las 5 entidades del documento.

Revision ID: 0001
Revises:
Create Date: 2026-12-01

Tablas: tipo_dispositivo, dispositivo, ejecucion, resultado_ejecucion,
notificacion. La tabla dispositivo sigue el esquema SQL de referencia del
documento; ir_json en ejecucion guarda la IR generada para cada programa.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tipo_dispositivo",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("nombre", sa.String(length=32), nullable=False),
        sa.Column("descripcion", sa.String(length=200), nullable=True),
        sa.Column(
            "estados_admitidos",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nombre"),
    )
    op.create_table(
        "dispositivo",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("tipo_id", sa.BigInteger(), nullable=False),
        sa.Column("identificador", sa.String(length=64), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("ubicacion", sa.String(length=120), nullable=True),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column(
            "configuracion",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "activo",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tipo_id"], ["tipo_dispositivo.id"], name="fk_dispositivo_tipo"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("identificador"),
    )
    op.create_table(
        "ejecucion",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column(
            "ir_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "resultado_ejecucion",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("ejecucion_id", sa.BigInteger(), nullable=False),
        sa.Column("dispositivo_id", sa.BigInteger(), nullable=True),
        sa.Column("linea", sa.Integer(), nullable=True),
        sa.Column("instruccion", sa.Text(), nullable=True),
        sa.Column("resultado", sa.String(length=24), nullable=False),
        sa.Column("mensaje", sa.Text(), nullable=True),
        sa.Column("codigo_error", sa.String(length=64), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ejecucion_id"], ["ejecucion.id"], name="fk_resultado_ejecucion"
        ),
        sa.ForeignKeyConstraint(
            ["dispositivo_id"],
            ["dispositivo.id"],
            name="fk_resultado_dispositivo",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "notificacion",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("ejecucion_id", sa.BigInteger(), nullable=True),
        sa.Column("mensaje", sa.Text(), nullable=False),
        sa.Column(
            "leida",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ejecucion_id"], ["ejecucion.id"], name="fk_notificacion_ejecucion"
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("notificacion")
    op.drop_table("resultado_ejecucion")
    op.drop_table("ejecucion")
    op.drop_table("dispositivo")
    op.drop_table("tipo_dispositivo")
