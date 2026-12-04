import discord
from discord import ui
from utils.db.schemas import UsersSc
from utils.get_rank import GetRank


class UserSec(ui.Section):
    def __init__(self, user: UsersSc, guild: discord.Guild, is_bold: bool = False, id: int | None = None) -> None:
        discord_user = guild.get_member(user.id)
        assert discord_user is not None
        rank = GetRank(user.rank_id)
        if rank is None:
            rank_name = "存在しないランク"
        else:
            rank_name = rank.rank_name
        if user.game_username is None or user.is_bedrock:
            avatar_url = discord_user.display_avatar.url
        else:
            avatar_url = f"https://mc-heads.net/avatar/{user.game_username}/100"
        accessory = ui.Thumbnail(avatar_url)
        name = "未設定" if user.game_username is None else user.game_username
        if is_bold:
            content = f"# <@{user.id}>\npoints: `{user.points}`\nrank: `{rank_name}`\nminecraft: **`{name}`**\n-# 統合版のプレイヤーは、頭に `BE_` が自動的につきます。"
        else:
            content = f"# <@{user.id}>\npoints: `{user.points}`\nrank: `{rank_name}`\nminecraft: `{name}`\n-# 統合版のプレイヤーは、頭に `BE_` が自動的につきます。"

        super().__init__(content, accessory=accessory, id=id)
