from sqlalchemy import Column, Integer, String, LargeBinary, Text, DateTime, ForeignKey, create_engine
from sqlalchemy.orm import relationship, sessionmaker, declarative_base
from datetime import datetime
from config import Config

Base = declarative_base()
engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)
Session = sessionmaker(bind=engine)

class User(Base):
    __tablename__ = 'user'
    id = Column(Integer, primary_key=True)
    username = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(200), nullable=False)
    passwords = relationship('PasswordEntry', backref='owner', lazy=True)

class PasswordEntry(Base):
    __tablename__ = 'password_entry'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('user.id'), nullable=False)
    application = Column(String(150), nullable=False)
    username = Column(String(150), nullable=False)
    encrypted_password = Column(LargeBinary, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(engine)


