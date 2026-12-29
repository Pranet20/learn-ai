import enum
from sqlalchemy import Boolean, Column, Integer, String, Text, ForeignKey, DateTime, Enum
from sqlalchemy.sql import func
from app.database import Base
class UserRole(enum.Enum):
    STUDENT = "student"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.STUDENT)
    subjects = Column(Text, default='{"Mathematics": 0, "Physics": 0, "Chemistry": 0, "Literature": 0}')

class Note(Base):
    # Legacy notes had no trustworthy owner. Keep them separate.
    __tablename__ = "student_notes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class StudyState(Base):
    __tablename__ = "study_state"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    events = Column(Text, nullable=False, default="[]")
    peers = Column(Text, nullable=False, default="[]")
    reminders = Column(Boolean, nullable=False, default=False)
    discovery = Column(Boolean, nullable=False, default=True)
    notifications = Column(Boolean, nullable=False, default=True)
    avatar = Column(Text)
