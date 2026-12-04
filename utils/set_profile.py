from utils.db.connection import get_session
from utils.db.models import Users
from utils.db.schemas import UsersSc
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

BEDROCK_PREFIX = "BE_"


def SetProfile(userid: int, mcid: str | None, is_bedrock: bool | None = None) -> tuple[bool, UsersSc]:
    """プロフィールを部分更新する。

    None の引数は「変更しない」という意味に統一する:
    - mcid=None      -> game_username は既存のまま
    - is_bedrock=None -> is_bedrock は既存のまま
    """
    was_valid = True

    with get_session() as session:
        try:
            with session.begin_nested():
                query = select(Users).where(Users.id == userid)
                user = session.execute(query).scalar()
                if user is None:
                    raise ValueError("User was not found")

                # prefix 判定は「更新後の is_bedrock」で行う
                effective_bedrock = user.is_bedrock if is_bedrock is None else is_bedrock

                if mcid is not None:
                    # BE勢は game_username に "BE_" を付けて登録する (既に付いていたら二重に付けない)
                    if effective_bedrock and not mcid.startswith(BEDROCK_PREFIX):
                        mcid = f"{BEDROCK_PREFIX}{mcid}"
                    user.game_username = mcid

                if is_bedrock is not None:
                    user.is_bedrock = is_bedrock
        except IntegrityError:
            was_valid = False
            user = session.execute(select(Users).where(Users.game_username == mcid)).scalar()
            if user is None:
                raise ValueError("literally how?")

        return was_valid, UsersSc(user.id, user.points, user.rank_id, user.game_username, user.is_bedrock)
