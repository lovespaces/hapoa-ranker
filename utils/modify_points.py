from utils.db.connection import get_session
from utils.db.models import Ranks, Users
from utils.get_user import GetUser
from utils.db.schemas import UsersSc
from utils.is_fourth import IsFourth
from utils.get_count import RanksCount
from sqlalchemy import select, func


def AddPoints(userid: int, points: int) -> UsersSc:
    GetUser(userid)

    with get_session() as session:
        query = select(Users).where(Users.id == userid).with_for_update()
        user = session.execute(query).scalar()
        if user is None:
            raise ValueError("User was not found.")
        user.points += points
        if user.points < 0:
            user.points = 0

        query = select(func.max(Ranks.id)).where(Ranks.required_points <= user.points, Ranks.id != -1)
        rank = session.execute(query).scalar()
        count = RanksCount() - 1
        if rank is not None:
            if user.rank_id != rank:
                if rank == count:
                    if IsFourth(rank):
                        user.rank_id = rank
                else:
                    user.rank_id = rank

        return UsersSc(user.id, user.points, user.rank_id, user.game_username, user.is_bedrock)
