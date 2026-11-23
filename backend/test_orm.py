from app.db import SessionLocal
from app.models import User

with SessionLocal() as session:
    # 1. 增：创建一个用户，存进去
    user = User(
        username="testuser",
        email="testuser@example.com",
        password_hash="hashed_password",
    )
    session.add(user)
    session.commit()
    print("新增后 id:", user.id)

    # 2. 查：按 email 把刚建的查出来
    found = session.query(User).filter_by(email="testuser@example.com").first()
    print("查到:", found.username)

    # 3. 改：把 username 改掉，保存
    found.username = "updateduser"
    session.commit()
    print("改后:", found.username)

    # 4. 删：删掉这个测试用户，保存（不留垃圾数据）
    session.delete(found)
    session.commit()
    print("删除完成")
