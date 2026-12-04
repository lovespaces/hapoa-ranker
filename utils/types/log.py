from enum import Enum


class LogType(Enum):
    NEWUSER = "データベースに存在しないユーザーのため、新規作成しました。"
    CHANGED_MCID = "このユーザーのマインクラフトのIDが変更されました。"
    NOT_EXISTS = "このプレイヤーはデータベースに登録されていません。\n`統合版のプレイヤーを探す場合は、BE_をつけてください。`"
