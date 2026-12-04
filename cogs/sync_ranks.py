import asyncio

import discord
from discord.ext import commands
from discord import app_commands

# utils import
from utils.get_user import GetUser, GetUserWithMCID, GetUserWithoutCreation
from utils.get_all_users import GetAllUsers
from utils.modify_points import AddPoints
from utils.apply_rank_roles import ApplyRankRole

from utils.types.log import LogType

import os
from dotenv import load_dotenv

load_dotenv()
editable = os.getenv("DISCORD_EDITABLE_ROLE_ID")
if editable is None:
    raise ValueError("DISCORD_EDITABLE_ROLE_ID is unavailable")


class SyncRanksCmd(commands.Cog):
    """運営用: DBの points に合わせて rank_id と Discordロールを同期する。

    前提: 外部 (Minecraftプラグイン等) は points だけを変更し、
    rank_id には触らないこと。rank_id の再計算は AddPoints(id, 0) が担う。
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._lock = asyncio.Lock()

    @app_commands.command(name="sync_ranks", description="ポイントに応じてランクロールを同期 (運営用)")
    @app_commands.describe(
        selector="対象プレイヤー (省略時は全員)",
        mcid="対象プレイヤーのMCID (selectorより優先)",
    )
    @app_commands.guild_only()
    async def sync_ranks(
        self,
        interaction: discord.Interaction,
        selector: discord.User | discord.Member | None = None,
        mcid: str | None = None,
    ):
        if (
            not isinstance(interaction.user, discord.Member)
            or not isinstance(interaction.guild, discord.Guild)
        ):
            return
        assert editable is not None
        editable_role = interaction.guild.get_role(int(editable))
        if editable_role not in interaction.user.roles:
            await interaction.response.send_message(
                "❗ ランク管理ができるロールを持っていません", ephemeral=True
            )
            return
        if self._lock.locked():
            await interaction.response.send_message(
                "❗ 同期が既に実行中です", ephemeral=True
            )
            return

        await interaction.response.defer(thinking=True, ephemeral=True)
        guild = interaction.guild

        async with self._lock:
            if selector is not None or mcid is not None:
                summary = await self._sync_one(interaction, guild, selector, mcid)
            else:
                summary = await self._sync_all(guild)

        await interaction.followup.send(summary, ephemeral=True)

    async def _sync_one(
        self,
        interaction: discord.Interaction,
        guild: discord.Guild,
        selector: discord.User | discord.Member | None,
        mcid: str | None,
    ) -> str:
        if mcid is not None:
            old_user = GetUserWithMCID(mcid)
            if old_user is None:
                return f"❗ {LogType.NOT_EXISTS.value}"
            member = guild.get_member(old_user.id)
            if member is None:
                try:
                    member = await guild.fetch_member(old_user.id)
                except discord.NotFound:
                    return "❗ 対象プレイヤーがサーバーにいません"
        else:
            assert selector is not None
            if not isinstance(selector, discord.Member):
                return "❗ 対象プレイヤーがサーバーにいません"
            member = selector
            old_user, _ = GetUser(selector.id)
        if old_user.rank_id == -1 and old_user.points == 0:
            return f"{member.mention} は未参加のため同期対象外です"
        new_user = AddPoints(old_user.id, 0)
        if old_user.rank_id == new_user.rank_id:
            return f"{member.mention} のランクに変更はありませんでした (points: {new_user.points})"

        error = await ApplyRankRole(member, old_user.rank_id, new_user.rank_id, guild)
        if error is not None:
            return f"❗ ロールを付与できませんでした。\n{error}"
        return (
            f"{member.mention} のランクを同期しました "
            f"(rank: {old_user.rank_id} -> {new_user.rank_id}, points: {new_user.points})"
        )

    async def _sync_all(self, guild: discord.Guild) -> str:
        changed: list[str] = []
        not_in_guild = 0
        failed = 0

        # 2周する: 1周目で最上位ランクから降格した人が枠を空け、
        # 2周目で次の候補者がその枠に昇格できるようにするため。
        # AddPoints(id, 0) は冪等なので、変更がない人は2周目も無変更で終わる。
        for _ in range(2):
            for user in GetAllUsers():
                old_user = GetUserWithoutCreation(user.id)
                if old_user is None:
                    continue
                if old_user.rank_id == -1 and old_user.points == 0:   # ← ここから
                    continue  # 未参加ユーザーは同期対象外 
                new_user = AddPoints(old_user.id, 0)
                if old_user.rank_id == new_user.rank_id:
                    continue

                member = guild.get_member(old_user.id)
                if member is None:
                    try:
                        member = await guild.fetch_member(old_user.id)
                    except discord.NotFound:
                        not_in_guild += 1
                        continue

                error = await ApplyRankRole(
                    member, old_user.rank_id, new_user.rank_id, guild
                )
                if error is not None:
                    failed += 1
                else:
                    changed.append(
                        f"- {member.display_name}: rank {old_user.rank_id} -> {new_user.rank_id}"
                    )

        lines = [f"同期が完了しました。変更: {len(changed)}件"]
        lines += changed
        if not_in_guild:
            lines.append(f"サーバー不在でスキップ: {not_in_guild}件 (DBのランクは更新済み)")
        if failed:
            lines.append(f"ロール付与に失敗: {failed}件")
        return "\n".join(lines)


async def setup(bot):
    await bot.add_cog(SyncRanksCmd(bot))
