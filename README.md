# 模拟抽卡插件（astrbot_plugin_gacha）

模拟原神 / 崩坏星穹铁道的抽卡插件，抽中概率可以在后台（WebUI）调控。

## 安装

1. 将 `astrbot_plugin_gacha` 文件夹放入 `AstrBot/data/plugins/` 目录；
2. 在 AstrBot WebUI 插件管理页点击「重载插件」或重启 AstrBot。

## 指令

| 指令 | 说明 |
| --- | --- |
| `抽卡` | 单抽 |
| `抽卡十连` | 十连抽 |
| `抽卡切换 原神` / `抽卡切换 星铁` | 切换卡池 |
| `抽卡配置` | 查看当前概率配置 |

## 后台调控概率

在 AstrBot WebUI → 插件管理 → 本插件 → 设置中，可修改以下参数：

- `default_pool`：默认卡池（genshin / hsr）
- `rate5`：五星基础概率，`0.006` = 0.6%
- `rate4`：四星基础概率，`0.051` = 5.1%
- `pity5`：五星保底抽数（默认 90）
- `pity4`：四星保底抽数（默认 10）

修改后点击保存并重载插件即可生效。

## 数据存储

保底计数存储在 `AstrBot/data/gacha_pity.json`，按群独立计数，重启不丢失。

## 提示

- 指令前是否需要唤醒前缀（如 `/` 或 `@机器人`）取决于 AstrBot 的 `wake_prefix` 设置。
- 角色池可在 `main.py` 顶部的 `POOLS` 字典中自定义。
