import discord
from utils.get_role import GetRole


async def ApplyRankRole(
    member: discord.Member,
    old_rank_id: int,
    new_rank_id: int,
    guild: discord.Guild,
) -> str | None:
    """ランク変更に伴うロール付け替えを行う。

    result.py / set_points.py / sync_ranks.py で重複していた処理の切り出し。
    成功したら None、失敗したらエラーメッセージを返す。
    """
    if old_rank_id == new_rank_id:
        return None

    if old_rank_id == -1:
        old_role = None
        roles = GetRole([new_rank_id], guild)
        if len(roles) != 1:
            return "ランク情報を取得できませんでした。"
        new_role = roles[0]
    else:
        roles = GetRole([old_rank_id, new_rank_id], guild)
        if len(roles) != 2:
            return "ランク情報を取得できませんでした。"
        old_role, new_role = roles

    if (old_role is None and old_rank_id != -1) or new_role is None:
        return "ランク用のロールが削除されているか、存在しません。"

    try:
        if old_role is not None:
            await member.remove_roles(old_role)
        await member.add_roles(new_role)
    except discord.Forbidden:
        return "付与するランクロールがボットのロールの下にあることを確認してください。"
    except discord.HTTPException:
        return "通信に失敗しました。"

    return None
