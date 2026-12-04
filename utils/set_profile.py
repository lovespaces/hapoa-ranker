from utils.db.connection import get_session
from utils.db.models import Users
from utils.db.schemas import UsersSc
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

BEDROCK_PREFIX = "BE_"


def SetProfile(userid: int, mcid: str | None, is_bedrock: bool = False) -> tuple[bool, UsersSc]:
    was_valid = True

    # BE勢は game_username に "BE_" を付けて登録する (既に付いていたら二重に付けない)
    # 重複チェック (IntegrityError 時の検索) も同じ値で引けるよう、DBアクセスの前に寄せる
    if is_bedrock and mcid is not None and not mcid.startswith(BEDROCK_PREFIX):
        mcid = f"{BEDROCK_PREFIX}{mcid}"

    with get_session() as session:
        try:
            with session.begin_nested():
                query = select(Users).where(Users.id == userid)
                user = session.execute(query).scalar()
                if user is None:
                    raise ValueError("User was not found")
                user.game_username = mcid
                user.is_bedrock = is_bedrock
        except IntegrityError:
            was_valid = False
            user = session.execute(select(Users).where(Users.game_username == mcid)).scalar()
            if user is None:
                raise ValueError("literally how?")

        return was_valid, UsersSc(user.id, user.points, user.rank_id, user.game_username, user.is_bedrock)
