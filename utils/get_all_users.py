from utils.db.connection import get_session
from utils.db.models import Users
from utils.db.schemas import UsersSc
from sqlalchemy import select


def GetAllUsers() -> list[UsersSc]:
    """全ユーザーを points 降順で取得する。

    同期時の処理順を points 降順にするのが重要:
    最上位ランクは IsFourth により保持者数に上限があるため、
    ポイントが高い人から順に確定させないと、枠の取り合いが
    処理順の運任せになってしまう。
    """
    with get_session() as session:
        query = select(Users).order_by(Users.points.desc(), Users.id.asc())
        users = session.execute(query).scalars().all()
        return [
            UsersSc(u.id, u.points, u.rank_id, u.game_username, u.is_bedrock)
            for u in users
        ]
