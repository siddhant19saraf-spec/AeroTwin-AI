"""
AeroTwin AI — Seed Data Script

Populates the database with reference data required for development and testing.
"""

import asyncio
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import get_settings
from app.models.base import Base

settings = get_settings()

SEED_USERS = [
    {"id": uuid.uuid4(), "email": "admin@aerotwin.ai", "display_name": "Admin User", "role": "super_admin", "region": None},
    {"id": uuid.uuid4(), "email": "engineer@aerotwin.ai", "display_name": "Engineer User", "role": "engineer", "region": "us-east"},
    {"id": uuid.uuid4(), "email": "pilot@aerotwin.ai", "display_name": "Pilot User", "role": "pilot", "region": "us-east"},
]

SEED_TOWERS = [
    {"id": uuid.uuid4(), "name": "Tower A-001", "tower_type": "lattice", "latitude": 40.7128, "longitude": -74.0060, "height": 45.0, "region": "us-east", "status": "active", "owner": "Telco Corp"},
    {"id": uuid.uuid4(), "name": "Tower B-002", "tower_type": "monopole", "latitude": 34.0522, "longitude": -118.2437, "height": 30.0, "region": "us-west", "status": "active", "owner": "Wireless Inc"},
    {"id": uuid.uuid4(), "name": "Tower C-003", "tower_type": "guyed", "latitude": 41.8781, "longitude": -87.6298, "height": 60.0, "region": "us-midwest", "status": "under_maintenance", "owner": "Telco Corp"},
]

SEED_DEFECT_CATALOG = [
    {"id": uuid.uuid4(), "defect_type": "rust_corrosion", "component": "structural_steel", "severity_default": "medium", "description": "Surface rust or corrosion on structural steel members"},
    {"id": uuid.uuid4(), "defect_type": "crack", "component": "concrete_foundation", "severity_default": "high", "description": "Crack in concrete foundation or base"},
    {"id": uuid.uuid4(), "defect_type": "loose_bolt", "component": "connection_joint", "severity_default": "medium", "description": "Loose or missing bolt at connection joint"},
    {"id": uuid.uuid4(), "defect_type": "antenna_damage", "component": "antenna", "severity_default": "high", "description": "Physical damage to antenna or RF equipment"},
    {"id": uuid.uuid4(), "defect_type": "paint_degradation", "component": "structural_steel", "severity_default": "low", "description": "Paint peeling or degraded on tower structure"},
    {"id": uuid.uuid4(), "defect_type": "vegetation_encroachment", "component": "surroundings", "severity_default": "medium", "description": "Vegetation growing within safety clearance zone"},
]


async def seed_database() -> None:
    engine = create_async_engine(settings.database_url)
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        from app.models import (
            User, Tower, Mission, Inspection, InspectionImage,
            Defect, DigitalTwinState, MaintenancePrediction, Report, Notification, AuditLog
        )

        existing = await session.get(User, SEED_USERS[0]["id"])
        if existing:
            print("Database already seeded. Skipping.")
            return

        for user_data in SEED_USERS:
            session.add(User(**user_data))

        for tower_data in SEED_TOWERS:
            session.add(Tower(**tower_data))

        for defect_data in SEED_DEFECT_CATALOG:
            session.add(DefectCatalog(**defect_data))

        await session.commit()
        print(f"Seeded {len(SEED_USERS)} users, {len(SEED_TOWERS)} towers, {len(SEED_DEFECT_CATALOG)} defect types.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())
