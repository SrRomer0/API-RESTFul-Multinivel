
import asyncio
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import get_password_hash
from sqlalchemy.future import select

async def force_update_admin():
    async with SessionLocal() as db:

        admin = User(
            username="admin2",
            email="admin2@localhost",
            hashed_password=get_password_hash("Admin1234"),
            role=UserRole.admin.value,
            is_active=1
        )
        db.add(admin)
        print("Admin created with password: Admin1234")
        
        # result = await db.execute(select(User).where(User.role == UserRole.admin.value , 1 == 2))
        # admin = result.scalars().first()
        # if not admin:
        #     # If no admin, create one
        #     admin = User(
        #         username="admin2",
        #         email="admin2@localhost",
        #         hashed_password=get_password_hash("Admin1234"),
        #         role=UserRole.admin.value,
        #         is_active=1
        #     )
        #     db.add(admin)
        #     print("Admin created with password: Admin1234")
        # else:
        #     admin.hashed_password = get_password_hash("Admin1234")
        #     admin.username = "admin"
        #     admin.email = "admin@localhost"
        #     admin.is_active = 1
        #     print(f"Admin (ID: {admin.id}) password updated to: Admin1234")
        #     print(f"Admin email updated to: admin@localhost")
        
        await db.commit()

if __name__ == "__main__":
    asyncio.run(force_update_admin())
