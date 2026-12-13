"""工业设计投标尺寸约束答疑。按命令和资源名称注册业务入口。"""
from domain import invite_handler
from domain import issue_handler
from domain import ask_handler
from domain import intersect_handler
from domain import reply_handler

ACTIONS = {
    'invite': invite_handler,
    'issue': issue_handler,
    'ask': ask_handler,
    'intersect': intersect_handler,
    'reply': reply_handler,
}
TABLES = {module.TABLE: module.Model for module in ACTIONS.values()}
NAME = '工业设计投标尺寸约束答疑'
