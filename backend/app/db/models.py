"""Modelos SQLAlchemy de CommandFlow.

Las 5 entidades del documento (sección Modelo de base de datos):
tipo_dispositivo, dispositivo, ejecucion, resultado_ejecucion y notificacion.
La tabla dispositivo sigue el esquema SQL de referencia del documento.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base declarativa de todos los modelos."""


class TipoDispositivo(Base):
    """Catálogo de tipos y estados admitidos (LED, ALARMA, VENTILADOR, CLIMA)."""

    __tablename__ = "tipo_dispositivo"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(200))
    estados_admitidos: Mapped[list] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    dispositivos: Mapped[list["Dispositivo"]] = relationship(back_populates="tipo")


class Dispositivo(Base):
    """Inventario SmartHome y configuración. La eliminación es lógica (activo)."""

    __tablename__ = "dispositivo"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    tipo_id: Mapped[int] = mapped_column(
        ForeignKey("tipo_dispositivo.id"), nullable=False
    )
    identificador: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    ubicacion: Mapped[str | None] = mapped_column(String(120))
    estado: Mapped[str] = mapped_column(String(24), nullable=False)
    configuracion: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"), default=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    tipo: Mapped["TipoDispositivo"] = relationship(back_populates="dispositivos")
    resultados: Mapped[list["ResultadoEjecucion"]] = relationship(
        back_populates="dispositivo"
    )


class Ejecucion(Base):
    """Cabecera del programa recibido: conserva el texto original y el estado global."""

    __tablename__ = "ejecucion"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    texto: Mapped[str] = mapped_column(Text, nullable=False)
    ir_json: Mapped[list | None] = mapped_column(JSONB)
    estado: Mapped[str] = mapped_column(String(24), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    resultados: Mapped[list["ResultadoEjecucion"]] = relationship(
        back_populates="ejecucion"
    )
    notificaciones: Mapped[list["Notificacion"]] = relationship(
        back_populates="ejecucion"
    )


class ResultadoEjecucion(Base):
    """Resultado por línea o instrucción. Puede referir a un dispositivo."""

    __tablename__ = "resultado_ejecucion"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    ejecucion_id: Mapped[int] = mapped_column(
        ForeignKey("ejecucion.id"), nullable=False
    )
    dispositivo_id: Mapped[int | None] = mapped_column(
        ForeignKey("dispositivo.id")
    )
    linea: Mapped[int | None] = mapped_column(Integer)
    instruccion: Mapped[str | None] = mapped_column(Text)
    resultado: Mapped[str] = mapped_column(String(24), nullable=False)
    mensaje: Mapped[str | None] = mapped_column(Text)
    codigo_error: Mapped[str | None] = mapped_column(String(64))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    ejecucion: Mapped["Ejecucion"] = relationship(back_populates="resultados")
    dispositivo: Mapped["Dispositivo | None"] = relationship(
        back_populates="resultados"
    )


class Notificacion(Base):
    """Mensajes generados por NOTIFICAR. La FK a ejecución es opcional."""

    __tablename__ = "notificacion"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    ejecucion_id: Mapped[int | None] = mapped_column(ForeignKey("ejecucion.id"))
    mensaje: Mapped[str] = mapped_column(Text, nullable=False)
    leida: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false"), default=False
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    ejecucion: Mapped["Ejecucion | None"] = relationship(
        back_populates="notificaciones"
    )
