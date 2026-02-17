from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.connection import Base

class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)  # ADMIN / USER

    # images = relationship("Images", back_populates="user")

class Images(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    original_filename = Column(String(255), nullable=False)
    is_private = Column(Boolean, default=False)

    current_version_id = Column(Integer, ForeignKey("image_versions.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ImageVersions(Base):
    __tablename__ = "image_versions"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, ForeignKey("images.id"), nullable=False)

    file_path = Column(String(255), nullable=False)
    processing_type = Column(String(50), nullable=False)
    format = Column(String(20), nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)



